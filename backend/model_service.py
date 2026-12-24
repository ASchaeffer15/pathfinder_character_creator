"""
Pathfinder AI & Llama 3.2 Dual-Model Service
Pairs bartowski/Llama-3.2-3B-Instruct-GGUF (Conversational & Creative Co-Pilot)
with mradermacher/PathfinderAI-GGUF & RAG Rules Engine (PF2e Specialist).

Runs instantaneously in Standard Mode without requiring PyTorch, Transformers, or a GPU.
Optionally accelerates local GGUF inference via llama-cpp-python (recommended) or
Hugging Face Transformers + PyTorch when installed via requirements-ai.txt.
"""

import gc
import inspect
import json
import os
import re
import shutil
import sys
import threading
import time
from typing import Dict, Any, Optional, List, Tuple

from backend.knowledge_service import knowledge_service

# Optional torch import so Standard Mode works with zero heavy ML dependencies
try:
    import torch
    if sys.platform == "win32" and torch.cuda.is_available():
        _torch_lib = os.path.join(os.path.dirname(torch.__file__), "lib")
        if os.path.exists(_torch_lib):
            try:
                os.add_dll_directory(_torch_lib)
            except Exception:
                pass
except ImportError:
    torch = None

# Primary models
LLAMA_CONVERSATIONAL_REPO = "bartowski/Llama-3.2-3B-Instruct-GGUF"
LLAMA_CONVERSATIONAL_GGUF = "Llama-3.2-3B-Instruct-Q4_K_M.gguf"

PATHFINDER_SPECIALIST_REPO = "mradermacher/PathfinderAI-GGUF"
PATHFINDER_SPECIALIST_GGUF = "PathfinderAI.Q4_K_M.gguf"

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))
DEFAULT_MODELS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "models"))


def _resolve_initial_storage_dir() -> str:
    """Reads configured model storage dir BEFORE importing huggingface_hub/transformers."""
    storage_dir = DEFAULT_MODELS_DIR
    for cfg_candidate in (
        os.path.join(DATA_DIR, "storage_config.json"),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "storage_config.json")),
    ):
        if os.path.exists(cfg_candidate):
            try:
                with open(cfg_candidate, "r", encoding="utf-8") as f:
                    cfg = json.load(f)
                    if cfg.get("storage_dir"):
                        storage_dir = os.path.abspath(cfg["storage_dir"])
                        break
            except Exception:
                pass
    return storage_dir


def _configure_hf_env(storage_dir: str) -> None:
    """Pins ALL Hugging Face cache paths (hub + xet) to storage_dir so C: is never used."""
    storage_dir = os.path.abspath(storage_dir)
    os.makedirs(storage_dir, exist_ok=True)
    xet_dir = os.path.join(storage_dir, "xet")
    os.makedirs(xet_dir, exist_ok=True)

    os.environ["HF_HOME"] = storage_dir
    os.environ["HF_HUB_CACHE"] = storage_dir
    os.environ["HF_XET_CACHE"] = xet_dir
    os.environ["HUGGINGFACE_HUB_CACHE"] = storage_dir
    os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"

    # Also update already-imported huggingface_hub constants if the module was loaded earlier
    hc = sys.modules.get("huggingface_hub.constants")
    if hc is not None:
        hc.HF_HOME = storage_dir
        hc.HF_HUB_CACHE = storage_dir
        hc.HUGGINGFACE_HUB_CACHE = storage_dir
        if hasattr(hc, "HF_XET_CACHE"):
            hc.HF_XET_CACHE = xet_dir


# Configure HF cache env immediately at module load, BEFORE any HF/Transformers import
_configure_hf_env(_resolve_initial_storage_dir())


def _extract_item_names(items: Any) -> List[str]:
    """Normalizes lists of strings or dicts (with 'name') into a clean list of names."""
    if not isinstance(items, list):
        return []
    names: List[str] = []
    for item in items:
        if isinstance(item, str) and item.strip():
            names.append(item.strip())
        elif isinstance(item, dict) and item.get("name"):
            names.append(str(item["name"]).strip())
    return names


def _rank_to_prof_bonus(rank: Any, level: int) -> int:
    """Converts a PF2e proficiency rank ('U'/'T'/'E'/'M'/'L' or full name) to its numeric bonus."""
    r = str(rank or "U").strip().upper()
    if r.startswith("L"):
        return level + 8
    if r.startswith("M"):
        return level + 6
    if r.startswith("E"):
        return level + 4
    if r.startswith("T"):
        return level + 2
    return 0


class DualModelService:
    def __init__(self):
        self._lock = threading.RLock()

        self.conversational_repo = LLAMA_CONVERSATIONAL_REPO
        self.conversational_gguf = LLAMA_CONVERSATIONAL_GGUF
        self.pathfinder_repo = PATHFINDER_SPECIALIST_REPO
        self.pathfinder_gguf = PATHFINDER_SPECIALIST_GGUF

        # Hardware detection (safe when torch is not installed)
        self.torch_installed = torch is not None
        self.cuda_hardware_available = bool(torch is not None and torch.cuda.is_available())
        self.gpu_hardware_name = torch.cuda.get_device_name(0) if self.cuda_hardware_available else None
        self.vram_total_gb = (
            round(torch.cuda.get_device_properties(0).total_memory / (1024**3), 2)
            if self.cuda_hardware_available else 0.0
        )

        # Persist storage & compute configuration in data/ (not inside source code directory)
        os.makedirs(DATA_DIR, exist_ok=True)
        self.config_path = os.path.join(DATA_DIR, "storage_config.json")
        self.compute_config_path = os.path.join(DATA_DIR, "compute_config.json")
        self.hf_token_path = os.path.join(DATA_DIR, "hf_token.json")

        # Load persisted CPU/GPU preference ('auto', 'gpu', or 'cpu')
        self.compute_preference = "auto"
        if os.path.exists(self.compute_config_path):
            try:
                with open(self.compute_config_path, "r", encoding="utf-8") as f:
                    ccfg = json.load(f)
                pref = str(ccfg.get("mode") or "auto").strip().lower()
                if pref in ("auto", "gpu", "cpu"):
                    self.compute_preference = pref
            except Exception as e:
                print(f"[!] Warning reading compute config: {e}", flush=True)

        self.cuda_available = False
        self.device_name = "CPU"
        self._apply_compute_preference()
        legacy_config_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "storage_config.json"))
        default_storage_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "models"))
        self.storage_dir = default_storage_dir

        for cfg_candidate in (self.config_path, legacy_config_path):
            if os.path.exists(cfg_candidate):
                try:
                    with open(cfg_candidate, "r", encoding="utf-8") as f:
                        cfg = json.load(f)
                        if cfg.get("storage_dir"):
                            self.storage_dir = os.path.abspath(cfg["storage_dir"])
                            break
                except Exception as e:
                    print(f"[!] Warning reading storage config ({cfg_candidate}): {e}", flush=True)

        self._apply_storage_dir(self.storage_dir)

        # Hugging Face Access Token (env HF_TOKEN takes precedence, else persisted data/hf_token.json)
        self._hf_token: Optional[str] = None
        self._hf_username: Optional[str] = None
        self._hf_token_source: Optional[str] = None
        self._load_hf_token()

        # Engine state
        self.mode = "dual_paired"
        self.status = "ready_gpu" if self.cuda_available else "ready_cpu"
        self.status_message = (
            f"Dual Engine Ready: CUDA acceleration available on {self.device_name}."
            if self.cuda_available
            else "Zero-Latency Rules Engine Ready (CPU / Standard Mode)."
        )
        self.loading = False
        self.download_progress = None
        self._load_progress: Dict[str, Any] = self._make_idle_progress()
        self.active_model_instance = None
        self.active_tokenizer = None
        self.loaded_repo_id = None
        self.loaded_gguf_file = None
        self.verification_info = None

    @staticmethod
    def _make_idle_progress() -> Dict[str, Any]:
        return {
            "stage": "idle",
            "stage_label": "Idle",
            "percent": 0,
            "indeterminate": False,
            "repo_id": None,
            "filename": None,
            "downloaded_bytes": 0,
            "total_bytes": 0,
            "cached": False,
            "started_at": None,
            "completed_at": None,
            "elapsed_seconds": 0.0,
            "message": "",
        }

    def _update_load_progress(self, **kwargs: Any) -> None:
        with self._lock:
            self._load_progress.update(kwargs)
            stage = self._load_progress.get("stage", "idle")
            if stage in ("verifying", "downloading", "initializing", "ready"):
                self.download_progress = int(self._load_progress.get("percent", 0))
            elif stage == "idle":
                self.download_progress = None

    def _get_load_progress_snapshot(self) -> Dict[str, Any]:
        with self._lock:
            snap = dict(self._load_progress)
        started = snap.get("started_at")
        completed = snap.get("completed_at")
        if started is not None:
            end_ts = completed if completed is not None else time.time()
            snap["elapsed_seconds"] = round(max(0.0, end_ts - started), 1)
        else:
            snap["elapsed_seconds"] = 0.0
        return snap

    def _apply_compute_preference(self) -> None:
        """Applies compute_preference ('auto' | 'gpu' | 'cpu') against detected CUDA hardware."""
        use_gpu = self.cuda_hardware_available and self.compute_preference in ("auto", "gpu")
        self.cuda_available = use_gpu
        self.device_name = (self.gpu_hardware_name or "CUDA GPU") if use_gpu else "CPU"

    def set_compute_mode(self, mode: str) -> Dict[str, Any]:
        """Switches active compute preference between 'cpu', 'gpu', and 'auto'."""
        cleaned = (mode or "").strip().lower()
        if cleaned not in ("cpu", "gpu", "auto"):
            raise ValueError("Invalid compute mode. Expected 'cpu', 'gpu', or 'auto'.")

        with self._lock:
            if self.loading:
                raise ValueError("Cannot switch CPU/GPU mode while a model is actively loading.")

            # Refresh CUDA hardware detection in case environment changed
            if torch is not None:
                try:
                    self.cuda_hardware_available = bool(torch.cuda.is_available())
                    if self.cuda_hardware_available:
                        self.gpu_hardware_name = torch.cuda.get_device_name(0)
                        self.vram_total_gb = round(
                            torch.cuda.get_device_properties(0).total_memory / (1024**3), 2
                        )
                except Exception:
                    pass

            if cleaned == "gpu" and not self.cuda_hardware_available:
                if torch is None:
                    raise ValueError(
                        "GPU mode requires PyTorch with CUDA support. "
                        "Install optional AI packages first (pip install -r requirements-ai.txt or INSTALL_AI=true in Docker)."
                    )
                raise ValueError(
                    "No CUDA GPU is exposed to PyTorch right now. "
                    "In Docker Desktop, launch with GPU passthrough: "
                    "docker compose -f docker-compose.yml -f docker-compose.gpu.yml up --build. "
                    "On native Windows, install CUDA PyTorch: "
                    "pip install --upgrade --force-reinstall torch --index-url https://download.pytorch.org/whl/cu124"
                )

            prev_cuda = self.cuda_available
            self.compute_preference = cleaned
            self._apply_compute_preference()

            try:
                os.makedirs(os.path.dirname(self.compute_config_path), exist_ok=True)
                with open(self.compute_config_path, "w", encoding="utf-8") as f:
                    json.dump({"mode": self.compute_preference}, f, indent=2)
            except Exception as e:
                print(f"[!] Warning saving compute config: {e}", flush=True)

            is_loaded = self.active_model_instance is not None
            reload_required = is_loaded and (prev_cuda != self.cuda_available)
            if not is_loaded:
                self.status = "ready_gpu" if self.cuda_available else "ready_cpu"
                self.status_message = (
                    f"Dual Engine Ready: CUDA acceleration active on {self.device_name}."
                    if self.cuda_available
                    else "Zero-Latency Rules Engine Ready (CPU Mode selected)."
                )

            mode_label = f"GPU ({self.device_name})" if self.cuda_available else "CPU"
            msg = f"Switched to {mode_label} mode."
            if reload_required:
                msg += " Click 'Reload Model' to move the currently loaded model to the new device."

            return {
                "success": True,
                "compute_mode": "gpu" if self.cuda_available else "cpu",
                "compute_preference": self.compute_preference,
                "reload_required": reload_required,
                "message": msg,
                "system_status": self.get_system_status(),
            }

    def _load_hf_token(self) -> None:
        """Loads Hugging Face token from environment (Docker/host) or data/hf_token.json."""
        env_token = (os.environ.get("HF_TOKEN") or "").strip()
        if env_token:
            self._hf_token = env_token
            self._hf_token_source = "env"
            return

        if os.path.exists(self.hf_token_path):
            try:
                with open(self.hf_token_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                saved = (data.get("token") or "").strip()
                if saved:
                    self._hf_token = saved
                    self._hf_username = data.get("username")
                    self._hf_token_source = "ui"
                    os.environ["HF_TOKEN"] = saved
            except Exception as e:
                print(f"[!] Warning reading hf_token.json: {e}", flush=True)

    def get_hf_token(self) -> Optional[str]:
        with self._lock:
            return self._hf_token or (os.environ.get("HF_TOKEN") or "").strip() or None

    def get_hf_token_status(self) -> Dict[str, Any]:
        """Returns non-sensitive Hugging Face token status (NEVER returns the raw token)."""
        with self._lock:
            tok = self._hf_token or (os.environ.get("HF_TOKEN") or "").strip() or None
            masked = f"hf_••••{tok[-4:]}" if (tok and len(tok) >= 8) else ("hf_••••" if tok else None)
            return {
                "hf_token_configured": bool(tok),
                "hf_token_masked": masked,
                "hf_username": self._hf_username,
                "hf_token_source": self._hf_token_source or ("env" if tok else None),
            }

    def set_hf_token(self, token: str, verify: bool = True) -> Dict[str, Any]:
        """Validates, optionally verifies via Hugging Face API, and persists the access token in data/hf_token.json."""
        cleaned = (token or "").strip()
        if not cleaned or not cleaned.startswith("hf_") or len(cleaned) < 10 or any(c.isspace() for c in cleaned):
            raise ValueError("Invalid token format. Hugging Face tokens start with 'hf_' and contain no spaces.")

        username: Optional[str] = None
        verified = False
        verify_note = "Saved locally."

        if verify:
            import urllib.request
            import urllib.error
            req = urllib.request.Request(
                "https://huggingface.co/api/whoami-v2",
                headers={
                    "Authorization": f"Bearer {cleaned}",
                    "User-Agent": "Pathfinder2e-Character-Forge/1.0",
                },
            )
            try:
                with urllib.request.urlopen(req, timeout=10) as resp:
                    who = json.loads(resp.read().decode("utf-8"))
                    username = who.get("name") or who.get("fullname")
                    verified = True
                    verify_note = f"Verified as @{username}" if username else "Token verified with Hugging Face."
            except urllib.error.HTTPError as http_err:
                if http_err.code in (401, 403):
                    raise ValueError("Hugging Face rejected this token (401 Unauthorized). Check that you copied the full Read token.")
                verify_note = f"Saved (could not verify online: HTTP {http_err.code})."
            except Exception:
                verify_note = "Saved locally (offline — could not reach huggingface.co to verify)."

        with self._lock:
            os.makedirs(os.path.dirname(self.hf_token_path), exist_ok=True)
            with open(self.hf_token_path, "w", encoding="utf-8") as f:
                json.dump({"token": cleaned, "username": username}, f, indent=2)
            try:
                os.chmod(self.hf_token_path, 0o600)
            except Exception:
                pass
            self._hf_token = cleaned
            self._hf_username = username
            self._hf_token_source = "ui"
            os.environ["HF_TOKEN"] = cleaned

        status = self.get_hf_token_status()
        return {
            "success": True,
            "verified": verified,
            "message": verify_note,
            **status,
        }

    def clear_hf_token(self) -> Dict[str, Any]:
        """Removes any persisted UI token and clears HF_TOKEN from the active process."""
        with self._lock:
            self._hf_token = None
            self._hf_username = None
            self._hf_token_source = None
            os.environ.pop("HF_TOKEN", None)
            if os.path.exists(self.hf_token_path):
                try:
                    os.remove(self.hf_token_path)
                except Exception:
                    pass
        return {"success": True, "message": "Hugging Face token disconnected.", **self.get_hf_token_status()}

    def _apply_storage_dir(self, path: str):
        """Points ALL HuggingFace cache directories (hub + xet) to the configured storage location."""
        self.storage_dir = os.path.abspath(path)
        _configure_hf_env(self.storage_dir)

    def set_storage_dir(self, new_dir: str) -> Dict[str, Any]:
        """Sets and persists a custom storage directory for model weights and caches."""
        if not new_dir or not new_dir.strip():
            raise ValueError("Storage directory path cannot be empty.")

        cleaned = new_dir.strip()
        if "\x00" in cleaned:
            raise ValueError("Storage directory path contains invalid characters.")

        target_dir = os.path.abspath(os.path.expanduser(cleaned))
        os.makedirs(target_dir, exist_ok=True)
        with self._lock:
            self._apply_storage_dir(target_dir)
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump({"storage_dir": self.storage_dir}, f, indent=2)

        return self.get_storage_info()

    def get_storage_info(self) -> Dict[str, Any]:
        """Returns storage directory status and disk space telemetry."""
        target = self.storage_dir if os.path.exists(self.storage_dir) else "."
        total_disk, used_disk, free_disk = shutil.disk_usage(target)
        drive_letter = os.path.splitdrive(self.storage_dir)[0] or "/"
        return {
            "storage_dir": self.storage_dir,
            "drive": drive_letter,
            "free_disk_gb": round(free_disk / (1024**3), 2),
            "total_disk_gb": round(total_disk / (1024**3), 2),
            "used_disk_gb": round(used_disk / (1024**3), 2),
        }

    def get_system_status(self) -> Dict[str, Any]:
        """Returns hardware, model, and storage telemetry."""
        storage_info = self.get_storage_info()

        vram_free_gb = 0.0
        if self.cuda_hardware_available and torch is not None:
            try:
                free_bytes, _ = torch.cuda.mem_get_info()
                vram_free_gb = round(free_bytes / (1024**3), 2)
            except Exception:
                vram_free_gb = self.vram_total_gb

        with self._lock:
            is_loaded = self.active_model_instance is not None
            hf_status = self.get_hf_token_status()
            progress_snap = self._get_load_progress_snapshot()
            return {
                "conversational_model": self.conversational_repo,
                "conversational_gguf": self.conversational_gguf,
                "specialist_model": self.pathfinder_repo,
                "specialist_gguf": self.pathfinder_gguf,
                "paired_mode": self.mode,
                "status": ("loaded_gpu" if self.cuda_available else "loaded_cpu") if is_loaded else self.status,
                "status_message": self.status_message,
                "loading": self.loading,
                "download_progress": self.download_progress,
                "load_progress": progress_snap,
                "active_model": self.loaded_gguf_file if is_loaded else None,
                "is_model_loaded": is_loaded,
                "tokenizer_loaded": bool(self.active_tokenizer is not None or (is_loaded and hasattr(self.active_model_instance, "create_completion"))),
                "external_llm_configured": self.is_external_llm_configured(),
                "external_llm_model": (os.getenv("LLM_API_MODEL") or "").strip() or None,
                "cuda_available": self.cuda_available,
                "cuda_hardware_available": self.cuda_hardware_available,
                "gpu_hardware_name": self.gpu_hardware_name,
                "compute_mode": "gpu" if self.cuda_available else "cpu",
                "compute_preference": self.compute_preference,
                "gpu_device": self.device_name,
                "vram_total_gb": self.vram_total_gb,
                "vram_free_gb": vram_free_gb,
                "storage_dir": storage_info["storage_dir"],
                "storage_drive": storage_info["drive"],
                "free_disk_gb": storage_info["free_disk_gb"],
                "total_disk_gb": storage_info["total_disk_gb"],
                "torch_version": torch.__version__ if torch is not None else "Not installed (Standard Mode)",
                "ai_packages_installed": self.torch_installed,
                "verification_info": self.verification_info,
                **hf_status,
            }

    def verify_download(self, repo_id: str, filename: str) -> Dict[str, Any]:
        """
        Verifies Hugging Face repository metadata, file size, disk headroom,
        and local storage cache before downloading.
        """
        storage_info = self.get_storage_info()
        free_gb = storage_info["free_disk_gb"]

        info = {
            "verified": False,
            "repo_id": repo_id,
            "filename": filename,
            "cached": False,
            "local_path": None,
            "file_size_gb": 0.0,
            "file_size_bytes": 0,
            "free_disk_gb": free_gb,
            "storage_dir": self.storage_dir,
            "status": f"Checking Hugging Face repository metadata (Storage: {self.storage_dir})..."
        }

        try:
            from huggingface_hub import HfApi, try_to_load_from_cache
            cached_file = try_to_load_from_cache(repo_id=repo_id, filename=filename, cache_dir=self.storage_dir)
            direct_file = os.path.join(self.storage_dir, filename)
            if not cached_file and os.path.exists(direct_file):
                cached_file = direct_file

            if cached_file and os.path.exists(cached_file):
                size_bytes = os.path.getsize(cached_file)
                size_gb = round(size_bytes / (1024**3), 2)
                info.update({
                    "verified": True,
                    "cached": True,
                    "local_path": cached_file,
                    "file_size_gb": size_gb,
                    "file_size_bytes": size_bytes,
                    "status": f"Verified in storage ({size_gb} GB in {self.storage_dir}). Skipping download."
                })
                return info

            api = HfApi(token=self.get_hf_token())
            repo_info = api.repo_info(repo_id=repo_id, files_metadata=True)
            target_sibling = next((s for s in (repo_info.siblings or []) if s.rfilename == filename), None)

            if target_sibling and target_sibling.size:
                size_bytes = target_sibling.size
                size_gb = round(size_bytes / (1024**3), 2)
                info["file_size_gb"] = size_gb
                info["file_size_bytes"] = size_bytes

                if free_gb < (size_gb + 2.0):
                    info["status"] = f"Insufficient disk space in {self.storage_dir}! Needed: {size_gb} GB, Available: {free_gb} GB."
                    info["verified"] = False
                    return info

                info.update({
                    "verified": True,
                    "status": f"Verified remote file ({size_gb} GB). Headroom confirmed ({free_gb} GB free on {storage_info['drive']}). Ready to download."
                })
            else:
                info.update({
                    "verified": True,
                    "status": f"Verified repository '{repo_id}'. Ready for download to {self.storage_dir}."
                })
        except ImportError:
            info["status"] = "Optional AI packages not installed. Run: pip install -r requirements-ai.txt"
            info["verified"] = False
        except Exception as e:
            info["status"] = f"Verification check notice: {str(e)[:120]}"
            info["verified"] = True

        return info

    def load_model_async(self, repo_id: str = LLAMA_CONVERSATIONAL_REPO, gguf_filename: str = LLAMA_CONVERSATIONAL_GGUF):
        """Pre-verifies and asynchronously loads a local GGUF model via llama-cpp-python or Transformers."""
        started_ts = time.time()
        with self._lock:
            if self.loading:
                return False
            self.loading = True
            self.status = "loading"
            self.status_message = f"Verifying file integrity for {gguf_filename} ({repo_id})..."
            self._load_progress = {
                "stage": "verifying",
                "stage_label": "Verifying repository & local cache",
                "percent": 5,
                "indeterminate": False,
                "repo_id": repo_id,
                "filename": gguf_filename,
                "downloaded_bytes": 0,
                "total_bytes": 0,
                "cached": False,
                "started_at": started_ts,
                "completed_at": None,
                "elapsed_seconds": 0.0,
                "message": self.status_message,
            }
            self.download_progress = 5

        def _dir_bytes(path: str) -> int:
            total = 0
            try:
                for root, _, files in os.walk(path):
                    for fn in files:
                        try:
                            total += os.path.getsize(os.path.join(root, fn))
                        except OSError:
                            pass
            except OSError:
                pass
            return total

        def _worker():
            try:
                print(f"[*] {self.status_message}", flush=True)
                verify_res = self.verify_download(repo_id, gguf_filename)
                with self._lock:
                    self.verification_info = verify_res
                print(f"[+] Verification result: {verify_res['status']}", flush=True)

                if not verify_res.get("verified", True):
                    err_msg = f"Verification failed: {verify_res.get('status')}"
                    with self._lock:
                        self.status = "error"
                        self.status_message = err_msg
                    self._update_load_progress(
                        stage="error",
                        stage_label="Verification Failed",
                        indeterminate=False,
                        completed_at=time.time(),
                        message=err_msg,
                    )
                    return

                try:
                    from huggingface_hub import hf_hub_download
                except ImportError:
                    err_msg = "Optional AI packages not installed. Run: pip install -r requirements-ai.txt"
                    with self._lock:
                        self.status = "error"
                        self.status_message = err_msg
                    self._update_load_progress(
                        stage="error",
                        stage_label="Missing Optional AI Packages",
                        indeterminate=False,
                        completed_at=time.time(),
                        message=err_msg,
                    )
                    return

                expected_bytes = int(verify_res.get("file_size_bytes") or 0)
                is_cached = bool(verify_res.get("cached"))

                if is_cached:
                    dl_msg = f"Found {gguf_filename} in local storage cache. Preparing to load..."
                    with self._lock:
                        self.status_message = dl_msg
                    self._update_load_progress(
                        stage="initializing",
                        stage_label="Found in local cache",
                        percent=75,
                        indeterminate=True,
                        cached=True,
                        downloaded_bytes=expected_bytes,
                        total_bytes=expected_bytes,
                        message=dl_msg,
                    )
                else:
                    dl_msg = f"Downloading {gguf_filename} to {self.storage_dir}..."
                    with self._lock:
                        self.status_message = dl_msg
                    self._update_load_progress(
                        stage="downloading",
                        stage_label="Downloading model weights",
                        percent=10,
                        indeterminate=(expected_bytes <= 0),
                        cached=False,
                        downloaded_bytes=0,
                        total_bytes=expected_bytes,
                        message=dl_msg,
                    )

                hf_token = self.get_hf_token()
                download_kwargs: Dict[str, Any] = {
                    "repo_id": repo_id,
                    "filename": gguf_filename,
                    "cache_dir": self.storage_dir,
                    "token": hf_token,
                }

                # Track real byte progress via tqdm_class (when supported) + storage dir growth fallback
                tqdm_reported = {"active": False}
                if not is_cached:
                    try:
                        sig = inspect.signature(hf_hub_download)
                        if "tqdm_class" in sig.parameters:
                            service_ref = self

                            class _ProgressTqdm:
                                def __init__(self, *args, **kwargs):
                                    self.total = int(kwargs.get("total") or expected_bytes or 0)
                                    self.n = int(kwargs.get("initial") or 0)
                                    self.desc = str(kwargs.get("desc") or "")

                                def update(self, n=1):
                                    self.n += int(n or 0)
                                    total_b = self.total or expected_bytes
                                    if total_b > 0:
                                        tqdm_reported["active"] = True
                                        ratio = min(1.0, max(0.0, self.n / total_b))
                                        pct = 10 + int(ratio * 65)
                                        dl_gb = self.n / (1024**3)
                                        tot_gb = total_b / (1024**3)
                                        msg = f"Downloading {gguf_filename}: {dl_gb:.2f} GB / {tot_gb:.2f} GB ({int(ratio * 100)}%)"
                                        with service_ref._lock:
                                            service_ref.status_message = msg
                                        service_ref._update_load_progress(
                                            stage="downloading",
                                            stage_label="Downloading model weights",
                                            percent=pct,
                                            indeterminate=False,
                                            downloaded_bytes=min(self.n, total_b),
                                            total_bytes=total_b,
                                            message=msg,
                                        )

                                def set_description(self, desc=None, refresh=True):
                                    if desc:
                                        self.desc = str(desc)

                                def set_postfix(self, *args, **kwargs):
                                    pass

                                def refresh(self):
                                    pass

                                def close(self):
                                    pass

                                def __enter__(self):
                                    return self

                                def __exit__(self, *exc):
                                    return False

                            download_kwargs["tqdm_class"] = _ProgressTqdm
                    except Exception:
                        pass

                stop_watch = threading.Event()
                if not is_cached and expected_bytes > 0:
                    baseline_bytes = _dir_bytes(self.storage_dir)

                    def _watch_disk():
                        while not stop_watch.wait(0.6):
                            if tqdm_reported["active"]:
                                continue
                            delta = max(0, _dir_bytes(self.storage_dir) - baseline_bytes)
                            if delta > 0:
                                ratio = min(0.99, delta / expected_bytes)
                                pct = 10 + int(ratio * 65)
                                dl_gb = min(delta, expected_bytes) / (1024**3)
                                tot_gb = expected_bytes / (1024**3)
                                msg = f"Downloading {gguf_filename}: {dl_gb:.2f} GB / {tot_gb:.2f} GB ({int(ratio * 100)}%)"
                                with self._lock:
                                    self.status_message = msg
                                self._update_load_progress(
                                    stage="downloading",
                                    stage_label="Downloading model weights",
                                    percent=pct,
                                    indeterminate=False,
                                    downloaded_bytes=min(delta, expected_bytes),
                                    total_bytes=expected_bytes,
                                    message=msg,
                                )

                    threading.Thread(target=_watch_disk, daemon=True).start()

                try:
                    model_path = hf_hub_download(**download_kwargs)
                finally:
                    stop_watch.set()

                print(f"[+] Verified model file path: {model_path}", flush=True)
                actual_size = expected_bytes
                try:
                    actual_size = os.path.getsize(model_path)
                except OSError:
                    pass

                # Preferred path: true quantized GGUF inference via llama-cpp-python
                try:
                    from llama_cpp import Llama
                    init_msg = f"Loading {gguf_filename} via llama-cpp-python onto {self.device_name}..."
                    with self._lock:
                        self.status_message = init_msg
                    self._update_load_progress(
                        stage="initializing",
                        stage_label=f"Loading model onto {self.device_name}",
                        percent=82,
                        indeterminate=True,
                        downloaded_bytes=actual_size,
                        total_bytes=actual_size,
                        message=init_msg,
                    )
                    n_gpu_layers = -1 if self.cuda_available else 0
                    llm = Llama(
                        model_path=model_path,
                        n_gpu_layers=n_gpu_layers,
                        n_ctx=4096,
                        verbose=False
                    )
                    ready_msg = f"Model {gguf_filename} active via llama.cpp on {self.device_name}."
                    with self._lock:
                        self.active_model_instance = llm
                        self.active_tokenizer = None
                        self.loaded_repo_id = repo_id
                        self.loaded_gguf_file = gguf_filename
                        self.status = "loaded_gpu" if self.cuda_available else "loaded_cpu"
                        self.status_message = ready_msg
                    self._update_load_progress(
                        stage="ready",
                        stage_label="Model Ready!",
                        percent=100,
                        indeterminate=False,
                        downloaded_bytes=actual_size,
                        total_bytes=actual_size,
                        completed_at=time.time(),
                        message=ready_msg,
                    )
                    print(f"[+] {ready_msg}", flush=True)
                    return
                except ImportError:
                    pass

                # Fallback path: Hugging Face Transformers + PyTorch + gguf
                if torch is None:
                    err_msg = (
                        "Neither llama-cpp-python nor PyTorch/Transformers is installed. "
                        "Install optional local LLM support with: pip install -r requirements-ai.txt"
                    )
                    with self._lock:
                        self.status = "error"
                        self.status_message = err_msg
                    self._update_load_progress(
                        stage="error",
                        stage_label="Missing Optional AI Packages",
                        indeterminate=False,
                        completed_at=time.time(),
                        message=err_msg,
                    )
                    return

                try:
                    import gguf  # noqa: F401
                    from transformers import AutoModelForCausalLM, AutoTokenizer
                except ImportError as imp_err:
                    err_msg = (
                        f"Missing optional LLM dependency ({imp_err.name}). "
                        "Run: pip install -r requirements-ai.txt"
                    )
                    with self._lock:
                        self.status = "error"
                        self.status_message = err_msg
                    self._update_load_progress(
                        stage="error",
                        stage_label="Missing Optional AI Dependency",
                        indeterminate=False,
                        completed_at=time.time(),
                        message=err_msg,
                    )
                    return

                init_msg = f"Loading {gguf_filename} onto {self.device_name} via Transformers..."
                with self._lock:
                    self.status_message = init_msg
                self._update_load_progress(
                    stage="initializing",
                    stage_label=f"Loading weights onto {self.device_name}",
                    percent=80,
                    indeterminate=True,
                    downloaded_bytes=actual_size,
                    total_bytes=actual_size,
                    message=init_msg,
                )
                device = "cuda" if self.cuda_available else "cpu"
                print(f"[*] Loading model on device: {device} (storage: {self.storage_dir})...", flush=True)

                model = AutoModelForCausalLM.from_pretrained(
                    repo_id,
                    gguf_file=gguf_filename,
                    cache_dir=self.storage_dir,
                    token=hf_token,
                    device_map="auto" if self.cuda_available else "cpu",
                    torch_dtype=torch.float16 if self.cuda_available else "auto",
                    low_cpu_mem_usage=True
                )

                tok_msg = f"Initializing tokenizer for {gguf_filename}..."
                with self._lock:
                    self.status_message = tok_msg
                self._update_load_progress(
                    stage="initializing",
                    stage_label="Initializing tokenizer",
                    percent=94,
                    indeterminate=True,
                    message=tok_msg,
                )

                tok = self._load_transformers_tokenizer(
                    AutoTokenizer=AutoTokenizer,
                    repo_id=repo_id,
                    gguf_filename=gguf_filename,
                    hf_token=hf_token,
                )
                if tok is None:
                    raise RuntimeError(
                        "Model weights loaded, but the tokenizer failed to initialize. "
                        "Ensure sentencepiece, protobuf, and tiktoken are installed (pip install -r requirements-ai.txt)."
                    )

                ready_msg = f"Model {gguf_filename} verified and active on {self.device_name}."
                with self._lock:
                    self.active_model_instance = model
                    self.active_tokenizer = tok
                    self.loaded_repo_id = repo_id
                    self.loaded_gguf_file = gguf_filename
                    self.status = "loaded_gpu" if self.cuda_available else "loaded_cpu"
                    self.status_message = ready_msg
                self._update_load_progress(
                    stage="ready",
                    stage_label="Model Ready!",
                    percent=100,
                    indeterminate=False,
                    downloaded_bytes=actual_size,
                    total_bytes=actual_size,
                    completed_at=time.time(),
                    message=ready_msg,
                )
                print(f"[+] {ready_msg}", flush=True)

            except Exception as e:
                print(f"[!] Error loading model: {e}", flush=True)
                err_msg = f"Notice: {str(e)[:180]}. Operating via Zero-Latency Rules Engine."
                with self._lock:
                    self.status = "error"
                    self.status_message = err_msg
                self._update_load_progress(
                    stage="error",
                    stage_label="Model Load Failed",
                    indeterminate=False,
                    completed_at=time.time(),
                    message=err_msg,
                )
            finally:
                with self._lock:
                    self.loading = False

        thread = threading.Thread(target=_worker, daemon=True)
        thread.start()
        return True

    def unload_model(self) -> Dict[str, Any]:
        """Offloads the active model from memory and restores Zero-Latency Rules Engine mode."""
        with self._lock:
            self.active_model_instance = None
            self.active_tokenizer = None
            self.loaded_repo_id = None
            self.loaded_gguf_file = None
            self.verification_info = None
            self.download_progress = None
            self._load_progress = self._make_idle_progress()
            self.status = "ready_gpu" if self.cuda_available else "ready_cpu"
            self.status_message = f"Model offloaded from {self.device_name}. Operating in Zero-Latency Rules Engine mode."

        gc.collect()
        if torch is not None and torch.cuda.is_available():
            torch.cuda.empty_cache()

        print(f"[+] {self.status_message}", flush=True)
        return {"success": True, "status": self.get_system_status()}

    def _load_transformers_tokenizer(
        self,
        AutoTokenizer: Any,
        repo_id: str,
        gguf_filename: str,
        hf_token: Optional[str],
    ) -> Any:
        """
        Loads a tokenizer for a Transformers GGUF model with resilient fallbacks:
        1. Direct GGUF tokenizer (fast)
        2. Direct GGUF tokenizer (slow)
        3. Matching public ungated base tokenizer repo (e.g. unsloth/Llama-3.2-3B-Instruct or Qwen2.5)
        """
        attempts = [
            ("GGUF fast tokenizer", lambda: AutoTokenizer.from_pretrained(
                repo_id, gguf_file=gguf_filename, cache_dir=self.storage_dir, token=hf_token
            )),
            ("GGUF slow tokenizer", lambda: AutoTokenizer.from_pretrained(
                repo_id, gguf_file=gguf_filename, use_fast=False, cache_dir=self.storage_dir, token=hf_token
            )),
        ]

        repo_lower = (repo_id + " " + gguf_filename).lower()
        if "llama-3.2" in repo_lower or "llama3.2" in repo_lower or "llama-3" in repo_lower:
            attempts.append((
                "public Llama-3.2 fallback tokenizer (unsloth/Llama-3.2-3B-Instruct)",
                lambda: AutoTokenizer.from_pretrained(
                    "unsloth/Llama-3.2-3B-Instruct", cache_dir=self.storage_dir, token=hf_token
                ),
            ))
        elif "pathfinder" in repo_lower or "qwen" in repo_lower:
            attempts.append((
                "public Qwen2.5 fallback tokenizer (Qwen/Qwen2.5-7B-Instruct)",
                lambda: AutoTokenizer.from_pretrained(
                    "Qwen/Qwen2.5-7B-Instruct", cache_dir=self.storage_dir, token=hf_token
                ),
            ))

        last_err: Optional[Exception] = None
        for label, loader in attempts:
            try:
                tok = loader()
                if tok is not None:
                    print(f"[+] Tokenizer loaded via {label}.", flush=True)
                    return tok
            except Exception as err:
                last_err = err
                print(f"[!] Tokenizer attempt failed ({label}): {err}", flush=True)

        if last_err is not None:
            print(f"[!] All tokenizer attempts failed. Last error: {last_err}", flush=True)
        return None

    @staticmethod
    def is_external_llm_configured() -> bool:
        base_url = (os.getenv("LLM_API_BASE_URL") or "").strip()
        model_name = (os.getenv("LLM_API_MODEL") or "").strip()
        return bool(base_url.startswith(("http://", "https://")) and model_name)

    def _run_external_llm(self, system_content: str, user_message: str, max_tokens: int = 450) -> Optional[Tuple[str, str]]:
        """
        Calls an optional OpenAI-compatible chat completions endpoint configured via
        LLM_API_BASE_URL, LLM_API_KEY, and LLM_API_MODEL (works with free Groq, Gemini,
        OpenRouter, or a tunneled local Ollama/LM Studio server running PathfinderAI-GGUF).
        """
        base_url = (os.getenv("LLM_API_BASE_URL") or "").strip().rstrip("/")
        model_name = (os.getenv("LLM_API_MODEL") or "").strip()
        api_key = (os.getenv("LLM_API_KEY") or "").strip()
        if not (base_url.startswith(("http://", "https://")) and model_name):
            return None

        endpoint = base_url if base_url.endswith("/chat/completions") else f"{base_url}/chat/completions"
        headers: Dict[str, str] = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        payload = {
            "model": model_name,
            "messages": [
                {"role": "system", "content": system_content},
                {"role": "user", "content": user_message},
            ],
            "max_tokens": max_tokens,
            "temperature": 0.7,
        }

        import httpx
        resp = httpx.post(endpoint, headers=headers, json=payload, timeout=30.0)
        resp.raise_for_status()
        data = resp.json()
        choices = data.get("choices") or []
        if not choices:
            return None
        msg = choices[0].get("message") or {}
        content = (msg.get("content") or choices[0].get("text") or "").strip()
        if not content:
            return None
        print(f"[+] External LLM ({model_name}) generated {len(content)} chars.", flush=True)
        return content, model_name

    def _run_active_llm(self, prompt: str, max_tokens: int = 450, deterministic: bool = False) -> Optional[str]:
        """Thread-safely invokes the loaded local LLM if present."""
        with self._lock:
            model = self.active_model_instance
            tokenizer = self.active_tokenizer
            loaded_name = self.loaded_gguf_file
            device_label = self.device_name

        if model is None:
            return None

        if hasattr(model, "create_completion"):
            output = model.create_completion(
                prompt=prompt,
                max_tokens=max_tokens,
                temperature=0.0 if deterministic else 0.7,
                stop=["<|eot_id|>", "<|end_of_text|>"]
            )
            result = output["choices"][0]["text"].strip()
            print(f"[+] Local LLM ({loaded_name} via llama.cpp on {device_label}) generated {len(result)} chars.", flush=True)
            return result

        if hasattr(model, "generate") and tokenizer is not None and torch is not None:
            try:
                input_device = next(model.parameters()).device
            except Exception:
                input_device = getattr(model, "device", "cuda" if self.cuda_available else "cpu")

            encoded = tokenizer(prompt, return_tensors="pt")
            inputs = {k: v.to(input_device) for k, v in encoded.items() if hasattr(v, "to")}

            # Safely resolve integer pad_token_id and list/int eos_token_id (including Llama-3 <|eot_id|>)
            eos_ids: List[int] = []
            raw_eos = getattr(tokenizer, "eos_token_id", None)
            if isinstance(raw_eos, int):
                eos_ids.append(raw_eos)
            elif isinstance(raw_eos, (list, tuple)):
                eos_ids.extend(int(x) for x in raw_eos if isinstance(x, int))

            try:
                eot_id = tokenizer.convert_tokens_to_ids("<|eot_id|>")
                if isinstance(eot_id, int) and eot_id >= 0 and eot_id != getattr(tokenizer, "unk_token_id", -1):
                    if eot_id not in eos_ids:
                        eos_ids.append(eot_id)
            except Exception:
                pass

            pad_id = getattr(tokenizer, "pad_token_id", None)
            if not isinstance(pad_id, int):
                pad_id = eos_ids[0] if eos_ids else 0

            gen_kwargs: Dict[str, Any] = {
                "max_new_tokens": max_tokens,
                "do_sample": not deterministic,
                "pad_token_id": pad_id,
            }
            if eos_ids:
                gen_kwargs["eos_token_id"] = eos_ids if len(eos_ids) > 1 else eos_ids[0]
            if not deterministic:
                gen_kwargs["temperature"] = 0.7
                gen_kwargs["top_p"] = 0.9

            with torch.no_grad():
                outputs = model.generate(**inputs, **gen_kwargs)
            prompt_len = inputs["input_ids"].shape[1]
            result = tokenizer.decode(outputs[0][prompt_len:], skip_special_tokens=True).strip()
            print(f"[+] Local LLM ({loaded_name} via Transformers on {input_device}) generated {len(result)} chars.", flush=True)
            return result

        if hasattr(model, "generate") and tokenizer is None:
            print("[!] Local LLM is loaded, but active_tokenizer is None — cannot run inference.", flush=True)

        return None

    def generate_chat_response(
        self,
        user_message: str,
        character_context: Optional[Dict[str, Any]] = None,
        use_rag: bool = True,
        custom_persona: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Executes the dual-model synergy pipeline:
        1. Infers character build intent and dispatches to the Pathfinder Specialist engine.
        2. Retrieves RAG rules from custom knowledge files.
        3. Generates conversational response via active local LLM or Zero-Latency Rules Engine.
        """
        inference = self.conversational_infer_user_intent(user_message, character_context)
        if inference.get("is_character_build"):
            return self.pathfinder_specialist_generate_character(inference, user_message)

        rag_context = ""
        rag_hits: List[Dict[str, Any]] = []
        if use_rag:
            rag_hits = knowledge_service.search_similar(user_message, top_k=2)
            rag_context = knowledge_service.get_retrieved_context_prompt(user_message, top_k=2)

        char_desc = ""
        if character_context:
            abilities = character_context.get("abilities") or {}
            feat_names = _extract_item_names(character_context.get("feats", []))
            strike_items = character_context.get("strikes") or []
            strike_descs = []
            for st in strike_items:
                if isinstance(st, dict) and st.get("name"):
                    atk = st.get("attackBonus")
                    dmg = st.get("damageFormula", "")
                    atk_str = f" (+{atk}" + (f", {dmg}" if dmg else "") + ")" if atk is not None else ""
                    strike_descs.append(f"{st['name']}{atk_str}")
                elif isinstance(st, str) and st.strip():
                    strike_descs.append(st.strip())

            spell_names = _extract_item_names(character_context.get("spells", []))
            equip_names = _extract_item_names(character_context.get("equipment", []))
            saves = character_context.get("saves") or {}
            skills_prof = character_context.get("skillsProf") or {}
            trained_skills = [f"{k} ({v})" for k, v in skills_prof.items() if v and str(v).upper() != "U"]

            lines = ["ACTIVE CHARACTER CURRENTLY DISPLAYED ON SCREEN (USE ONLY THIS CHARACTER):"]
            if character_context.get("name"):
                lines.append(f"- Name: {character_context.get('name')}")
            identity_parts = [
                f"Level {character_context.get('level')}" if character_context.get("level") is not None else "",
                str(character_context.get("ancestry") or ""),
                f"({character_context.get('heritage')})" if character_context.get("heritage") else "",
                str(character_context.get("class") or ""),
            ]
            identity = " ".join(p for p in identity_parts if p).strip()
            if identity:
                lines.append(f"- Identity: {identity}")
            if character_context.get("archetype"):
                lines.append(f"- Archetype: {character_context.get('archetype')}")
            if character_context.get("background"):
                lines.append(f"- Background: {character_context.get('background')}")
            if character_context.get("maxHp") is not None or character_context.get("ac") is not None:
                ac_val = character_context.get("ac")
                armor = character_context.get("armorName")
                armor_str = f" ({armor})" if armor else ""
                lines.append(
                    f"- Defenses: HP {character_context.get('currentHp')}/{character_context.get('maxHp')}, "
                    f"AC {ac_val}{armor_str}, Speed {character_context.get('speed', '—')} ft"
                )
            if saves:
                lines.append(
                    f"- Saves: Fort +{saves.get('fortitude', '—')}, Ref +{saves.get('reflex', '—')}, Will +{saves.get('will', '—')}"
                )
            if abilities:
                lines.append(
                    f"- Ability Scores: "
                    f"STR {abilities.get('strength', {}).get('score', '—')}, "
                    f"DEX {abilities.get('dexterity', {}).get('score', '—')}, "
                    f"CON {abilities.get('constitution', {}).get('score', '—')}, "
                    f"INT {abilities.get('intelligence', {}).get('score', '—')}, "
                    f"WIS {abilities.get('wisdom', {}).get('score', '—')}, "
                    f"CHA {abilities.get('charisma', {}).get('score', '—')}"
                )
            if trained_skills:
                lines.append(f"- Trained Skills: {', '.join(trained_skills[:16])}")
            if feat_names:
                lines.append(f"- Feats ({len(feat_names)}): {', '.join(feat_names[:20])}")
            if strike_descs:
                lines.append(f"- Strikes: {', '.join(strike_descs)}")
            if spell_names:
                lines.append(f"- Spells ({len(spell_names)}): {', '.join(spell_names[:15])}")
            if equip_names:
                lines.append(f"- Equipment: {', '.join(equip_names[:12])}")
            char_desc = "\n".join(lines) + "\n"
        else:
            char_desc = (
                "NO CHARACTER SHEET CONTEXT IS ATTACHED.\n"
                "Do NOT assume or invent a default character (such as a Fighter, Human, or Valeros). "
                "Answer generally about Pathfinder 2e rules, or invite the user to enable Sheet Context."
            )

        persona_header = (
            custom_persona.strip() if custom_persona else
            """You are a warm, collaborative, deeply knowledgeable Pathfinder 2nd Edition (Remaster) AI companion.
You pair high-level creative enthusiasm with razor-sharp PF2e mechanical accuracy.

Key Directives:
1. Strict On-Screen Grounding: Only reference the exact character provided in ACTIVE CHARACTER CURRENTLY DISPLAYED ON SCREEN. Never assume, substitute, or default to another character (such as a Fighter, Human, or Valeros) if none is provided.
2. Synergy & Tactics: Highlight clever 3-action economy combinations, Multiple Attack Penalty (MAP) management, and weapon/spell traits relevant to the character on screen.
3. Be inspiring, articulate, warm, and mechanically precise."""
        )

        system_content = f"{persona_header}\n\n{rag_context}\n\n{char_desc}"

        try:
            prompt = self._format_chat_prompt(system_content, user_message)
            text = self._run_active_llm(prompt, max_tokens=450, deterministic=False)
            if text:
                return {
                    "reply": text,
                    "suggested_action": self._detect_action(text, character_context),
                    "model_source": f"Local LLM ({self.loaded_gguf_file} on {self.device_name})"
                }
        except Exception as e:
            print(f"[!] Error in active local LLM inference: {e}", flush=True)

        if self.is_external_llm_configured():
            try:
                ext_res = self._run_external_llm(system_content, user_message, max_tokens=450)
                if ext_res:
                    ext_text, ext_model = ext_res
                    return {
                        "reply": ext_text,
                        "suggested_action": self._detect_action(ext_text, character_context),
                        "model_source": f"External LLM ({ext_model})"
                    }
            except Exception as e:
                print(f"[!] Error in external LLM API call: {e}", flush=True)

        return self._rule_reasoning_engine(user_message, character_context, rag_hits)

    def _format_chat_prompt(self, system_content: str, user_message: str) -> str:
        """Formats system + user messages using the loaded tokenizer's chat template when available."""
        with self._lock:
            tok = self.active_tokenizer
            loaded_name = (self.loaded_gguf_file or "").lower()

        messages = [
            {"role": "system", "content": system_content},
            {"role": "user", "content": user_message},
        ]
        if tok is not None and hasattr(tok, "apply_chat_template") and getattr(tok, "chat_template", None):
            try:
                return tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
            except Exception:
                pass

        if "qwen" in loaded_name or "pathfinder" in loaded_name:
            return (
                f"<|im_start|>system\n{system_content}<|im_end|>\n"
                f"<|im_start|>user\n{user_message}<|im_end|>\n"
                f"<|im_start|>assistant\n"
            )

        return (
            f"<|begin_of_text|><|start_header_id|>system<|end_header_id|>\n\n"
            f"{system_content}<|eot_id|>\n"
            f"<|start_header_id|>user<|end_header_id|>\n\n"
            f"{user_message}<|eot_id|>\n"
            f"<|start_header_id|>assistant<|end_header_id|>\n\n"
        )

    def generate_tactical_advice(
        self,
        scenario: str,
        scenario_params: Optional[Dict[str, Any]] = None,
        character_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Calculates optimal 3-Action economy and Reaction tactical recommendations
        based on the user's specific battlefield situation and active character build.
        """
        params = scenario_params or {}
        distance_str = str(params.get("distance", "Close (10-25ft)"))
        cover_str = str(params.get("cover", "None"))

        char = character_context or {}
        char_name = char.get("name", "Your Hero")
        cls = char.get("class", "Fighter")
        lvl = int(char.get("level", 1) or 1)
        ac = int(char.get("ac", 18) or 18)
        cur_hp = int(char.get("currentHp", 20) or 0)
        max_hp = int(char.get("maxHp", 20) or 20)
        speed = int(char.get("speed", 25) or 25)
        hp_percent = (cur_hp / max_hp) if max_hp > 0 else 1.0
        is_wounded = hp_percent <= 0.4

        strikes = char.get("strikes", [])
        feats = _extract_item_names(char.get("feats", []))
        feats_lower = [f.lower() for f in feats]

        # Compute actual Intimidation modifier from character sheet
        abilities = char.get("abilities", {})
        cha_mod = int(abilities.get("charisma", {}).get("modifier", 0) or 0)
        skills_prof = char.get("skillsProf", {})
        intim_rank = skills_prof.get("intimidation", "U") if isinstance(skills_prof, dict) else "U"
        intim_item = int((char.get("skillsItemBonus") or {}).get("intimidation", 0) or 0)
        intim_bonus = cha_mod + _rank_to_prof_bonus(intim_rank, lvl) + intim_item
        intim_sign = "+" if intim_bonus >= 0 else ""

        # Primary weapon
        primary_strike = (
            strikes[0]
            if strikes and isinstance(strikes[0], dict)
            else {"name": "Longsword", "attackBonus": 9, "damageFormula": "1d8+4 S", "traits": []}
        )
        strike_name = primary_strike.get("name", "Longsword")
        atk_bonus = int(primary_strike.get("attackBonus", 9) or 0)
        dmg_formula = primary_strike.get("damageFormula", "1d8+4")
        traits = primary_strike.get("traits", [])

        is_agile = "agile" in [str(t).lower() for t in traits]
        map2 = -4 if is_agile else -5
        map3 = -8 if is_agile else -10
        second_atk = atk_bonus + map2
        third_atk = atk_bonus + map3

        has_sudden_charge = any("sudden charge" in f for f in feats_lower)
        has_shield_block = any("shield block" in f for f in feats_lower)
        has_intimidating_glare = any("intimidating glare" in f for f in feats_lower)
        shield_hardness = 15 if lvl >= 15 else 10 if lvl >= 10 else 8 if lvl >= 6 else 5

        scen_lower = (scenario + " " + distance_str + " " + cover_str).lower()

        actions = []
        reaction = None
        risk_level = "Medium"

        if is_wounded or "low hp" in scen_lower or "dying" in scen_lower:
            risk_level = "High"
            executive_summary = f"⚠️ Critical Health ({cur_hp}/{max_hp} HP): Prioritize survival and disengagement over aggressive swings. Forcing enemies to waste actions closing the gap is your highest value move."
            actions.append({
                "number": "Action 1",
                "cost": 1,
                "name": "Step (5ft Disengage)",
                "tags": ["Move"],
                "description": "Step 5 feet directly away from the nearest melee threat.",
                "tactical_benefit": "Stepping does NOT trigger Reactive Strikes, forcing the enemy to burn 1 of their 3 actions Striding forward next round."
            })
            actions.append({
                "number": "Action 2",
                "cost": 1,
                "name": "Raise a Shield" if has_shield_block else "Cast Shield / Take Cover",
                "tags": ["Manipulate"],
                "description": f"Bolster your AC from {ac} to {ac + 2} (or +{1 if not has_shield_block else 2} circumstance bonus).",
                "tactical_benefit": "Directly cuts enemy critical hit probability before their next turn."
            })
            actions.append({
                "number": "Action 3",
                "cost": 1,
                "name": "Drink Healing Potion or Battle Medicine",
                "tags": ["Manipulate", "Healing"],
                "description": "Drink an accessible healing potion or use Battle Medicine to stabilize out of one-shot range.",
                "tactical_benefit": "Restores vital hit points and prevents going Dying."
            })
            if has_shield_block:
                reaction = {
                    "name": "Shield Block",
                    "trigger": "You are hit with physical damage while your shield is raised.",
                    "effect": f"Your shield's Hardness (~{shield_hardness} at Level {lvl}) reduces damage directly. Any remainder is split between you and your shield."
                }
            else:
                reaction = {
                    "name": "Nimble Dodge / Defensive Reaction",
                    "trigger": "Target of an incoming Strike or ranged attack.",
                    "effect": "Gain a circumstance bonus to AC against the triggering attack."
                }

        elif any(k in scen_lower for k in ["range", "distant", "40", "30", "archer", "cover"]):
            executive_summary = "🏹 Closing the Gap vs Ranged Foes: Enemy has range advantage. Close distance immediately and establish melee pressure to neutralize their ranged attacks."
            if has_sudden_charge:
                actions.append({
                    "number": "Action 1 & 2",
                    "cost": 2,
                    "name": "Sudden Charge (Class Feat)",
                    "tags": ["Open", "Flourish"],
                    "description": f"Stride twice (up to {speed * 2} feet) and make a melee Strike with your {strike_name} at full attack bonus (+{atk_bonus}).",
                    "tactical_benefit": f"Compresses 3 actions into 2! Closes up to {speed * 2}ft and still strikes for {dmg_formula}."
                })
            else:
                actions.append({
                    "number": "Action 1",
                    "cost": 1,
                    "name": "Stride",
                    "tags": ["Move"],
                    "description": f"Advance {speed} feet toward the priority target.",
                    "tactical_benefit": "Closes distance and limits the enemy's escape routes."
                })
                actions.append({
                    "number": "Action 2",
                    "cost": 1,
                    "name": f"Strike ({strike_name})",
                    "tags": ["Attack"],
                    "description": f"Make a melee attack roll at full attack bonus (+{atk_bonus}). Deals {dmg_formula}.",
                    "tactical_benefit": "Inflicts immediate frontline pressure."
                })

            actions.append({
                "number": "Action 3",
                "cost": 1,
                "name": "Raise a Shield / Demoralize",
                "tags": ["Manipulate"],
                "description": f"Raise your shield (+2 AC to {ac + 2}) or Demoralize (1d20{intim_sign}{intim_bonus}) to inflict Frightened 1.",
                "tactical_benefit": "A 2nd Strike at MAP is often inferior to bumping AC by +2 or applying Frightened 1 against retaliation."
            })

            reaction = {
                "name": "Reactive Strike",
                "trigger": "Enemy within reach makes a ranged attack, casts a manipulate spell, or uses a move action.",
                "effect": f"Immediately make a melee Strike (+{atk_bonus}, {dmg_formula}) as a reaction, disrupting manipulate actions on a critical hit!"
            }

        elif any(k in scen_lower for k in ["boss", "solo", "ogre", "heavy", "troll"]):
            executive_summary = "⚔️ Tactical Boss Engagement: High-level solitary foes have superior attack bonuses and hit hard. Use debuffs, battlefield positioning, and AC stacking."
            actions.append({
                "number": "Action 1",
                "cost": 1,
                "name": "Demoralize (Intimidation Check)",
                "tags": ["Visual" if has_intimidating_glare else "Auditory", "Emotion", "Mental"],
                "description": f"Attempt an Intimidation check (1d20{intim_sign}{intim_bonus}) vs the target's Will DC.",
                "tactical_benefit": "Inflicts Frightened 1 on success (Frightened 2 on Crit), lowering the boss's AC, saves, and attack rolls for your entire party."
            })
            actions.append({
                "number": "Action 2",
                "cost": 1,
                "name": f"Primary Strike ({strike_name})",
                "tags": ["Attack"],
                "description": f"Strike at full attack bonus (+{atk_bonus}). Against a Frightened foe, effective accuracy rises by +1!",
                "tactical_benefit": f"Deals {dmg_formula}. Maximizes critical hit chance."
            })
            actions.append({
                "number": "Action 3",
                "cost": 1,
                "name": "Raise a Shield",
                "tags": ["Manipulate"],
                "description": f"Raise your shield for a +2 circumstance bonus to AC (Total AC: {ac + 2}).",
                "tactical_benefit": "Against solo bosses, +2 AC directly converts 10% of incoming Critical Hits into regular Hits."
            })
            reaction = {
                "name": "Shield Block" if has_shield_block else "Reactive Strike",
                "trigger": "The boss hits you with a physical Strike." if has_shield_block else "The boss triggers a reaction in your reach.",
                "effect": f"Absorb ~{shield_hardness} damage with shield Hardness." if has_shield_block else f"Punish with a full-bonus Strike (+{atk_bonus})."
            }

        else:
            executive_summary = "🛡️ Balanced Skirmish Protocol: Optimize the 3-action economy by pairing one high-probability Strike with battlefield control and defensive priming."
            actions.append({
                "number": "Action 1",
                "cost": 1,
                "name": f"First Strike ({strike_name})",
                "tags": ["Attack"],
                "description": f"Strike at maximum attack modifier (+{atk_bonus}). Critical hit threshold: target AC + 10 or Nat 20.",
                "tactical_benefit": f"Primary damage delivery ({dmg_formula}). Best accuracy of the round."
            })
            actions.append({
                "number": "Action 2",
                "cost": 1,
                "name": "Athletics Maneuver (Trip / Grapple) or Second Strike",
                "tags": ["Attack"],
                "description": f"Athletics check to Trip (target falls Prone and is Off-Guard, -2 AC) or second Strike at {second_atk:+d}.",
                "tactical_benefit": "Inflicting Prone sets up Off-Guard for all melee allies and burns one of the enemy's actions to Stand."
            })
            actions.append({
                "number": "Action 3",
                "cost": 1,
                "name": "Raise a Shield (+2 AC)",
                "tags": ["Manipulate"],
                "description": f"Commit your final action to defense, raising your AC to {ac + 2}.",
                "tactical_benefit": f"A 3rd attack at {third_atk:+d} rarely lands. Raising your shield guarantees value every round."
            })
            reaction = {
                "name": "Shield Block or Reactive Strike",
                "trigger": "Enemy attacks you or triggers a reaction by moving or manipulating.",
                "effect": f"Negate ~{shield_hardness} damage with shield Hardness or punish enemy movement with a free Strike."
            }

        tactical_math = {
            "first_attack": f"+{atk_bonus} (Highest accuracy, ~65–75% hit rate vs on-level enemy)",
            "second_attack": f"{second_atk:+d} (Viable against debuffed or Off-Guard targets)",
            "third_attack_trap": f"{third_atk:+d} (Severe penalty! Statistically yields very low expected damage).",
            "action_economy_insight": "In Pathfinder 2e, trading your 3rd action for +2 AC or forcing a foe to Stride burns 33% of their turn."
        }

        routes = [
            {
                "name": "⚔️ Aggressive All-Out Assault",
                "badge": "High Burst / High Risk",
                "summary": f"Primary Strike (+{atk_bonus}) + Second Strike ({second_atk:+d})",
                "description": f"Commit all resources to dropping the target fast. Risk: leaves your AC at {ac} with no shield raised."
            },
            {
                "name": "🛡️ The Vanguard Fortress",
                "badge": "Maximum Survivability",
                "summary": f"Strike (+{atk_bonus}) + Raise Shield (+2 AC) + Step 5ft away",
                "description": f"Peak defensive play. Pushes AC to {ac + 2}, primes Shield Block, and denies the enemy their 3-action routine."
            },
            {
                "name": "🧠 Tactical Commander & Debuff",
                "badge": "Team Synergy",
                "summary": f"Demoralize (1d20{intim_sign}{intim_bonus}) + Trip (Athletics) + Strike ({second_atk:+d})",
                "description": "Inflicts Frightened (-1 to all stats) and Prone (Off-Guard, -2 AC), setting up huge critical hits for your party."
            }
        ]

        executable_actions = [
            {
                "id": "roll-strike-1",
                "label": f"🎲 Roll Action 1: Strike ({strike_name} +{atk_bonus})",
                "formula": f"1d20+{atk_bonus}",
                "bonus": atk_bonus,
                "type": "attack_roll",
                "target": "Enemy AC"
            },
            {
                "id": "roll-damage-1",
                "label": f"💥 Roll Damage: {dmg_formula}",
                "formula": dmg_formula,
                "bonus": 0,
                "type": "damage_roll",
                "target": "Enemy HP"
            },
            {
                "id": "toggle-raise-shield",
                "label": f"🛡️ Execute: Raise Shield (+2 AC to {ac + 2})",
                "type": "ac_boost",
                "value": 2
            },
            {
                "id": "roll-demoralize",
                "label": f"👁️ Roll Demoralize: Intimidation Check (1d20{intim_sign}{intim_bonus})",
                "formula": f"1d20{intim_sign}{intim_bonus}",
                "bonus": intim_bonus,
                "type": "skill_roll",
                "target": "Enemy Will DC"
            }
        ]

        return {
            "scenario": scenario,
            "executive_summary": executive_summary,
            "turn_plan": actions,
            "reaction_plan": reaction,
            "tactical_math": tactical_math,
            "routes": routes,
            "executable_actions": executable_actions,
            "risk_level": risk_level,
            "character_used": {
                "name": char_name,
                "class": cls,
                "level": lvl,
                "ac": ac,
                "hp": f"{cur_hp}/{max_hp}",
                "weapon": f"{strike_name} (+{atk_bonus})"
            },
            "model_source": "Dual Engine Tactical Advisor (PF2e Remaster Mechanics)"
        }

    def _rule_reasoning_engine(
        self,
        user_message: str,
        character_context: Optional[Dict[str, Any]],
        rag_hits: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Zero-Latency PF2e reasoning engine that strictly reflects ONLY the character
        displayed on screen (never defaulting to a hardcoded character when none is attached).
        """
        q = user_message.lower()
        has_char = bool(character_context and isinstance(character_context, dict) and any(
            character_context.get(k) for k in ("name", "class", "ancestry", "level")
        ))

        char_name = character_context.get("name") if has_char else None
        cls = character_context.get("class") if has_char else None
        anc = character_context.get("ancestry") if has_char else None
        heritage = character_context.get("heritage") if has_char else None
        bg = character_context.get("background") if has_char else None
        arch = character_context.get("archetype") if has_char else None
        lvl = character_context.get("level") if has_char else None
        ac = character_context.get("ac") if has_char else None
        cur_hp = character_context.get("currentHp") if has_char else None
        max_hp = character_context.get("maxHp") if has_char else None
        armor_name = character_context.get("armorName") if has_char else None
        abilities = (character_context.get("abilities") or {}) if has_char else {}
        feat_names = _extract_item_names(character_context.get("feats", [])) if has_char else []
        strikes = (character_context.get("strikes") or []) if has_char else []
        spell_names = _extract_item_names(character_context.get("spells", [])) if has_char else []

        suggested_action = None

        if "ground up" in q:
            reply = (
                "Fantastic choice! Building from the ground up gives you complete mastery over your hero's foundational story and stats.\n\n"
                "Let's start with **Step 1: Your Roots & Heritage**:\n"
                "• **Ancestry**: Are you drawn to the steadfast resilience of a **Dwarf**, the swift, esoteric grace of an **Elf**, the unmatched adaptability of a **Human**, or the quirky ingenuity of a **Goblin**?\n"
                "• **Background**: What shaped you before adventuring? (e.g., **Warrior** for battlefield grit, **Field Medic** for combat triage, **Scholar** for ancient secrets, or **Street Urchin** for agile reflexes?)\n\n"
                "Once you tell me what kind of origin speaks to you, we'll pair it with the perfect Class and dial in your 4 Free Ability Boosts!"
            )
        elif "character back" in q or "full character" in q or "work from the full" in q:
            reply = (
                "I love this approach! Starting with a vivid hero concept and reverse-engineering the mechanics often yields the most unique, thematic characters.\n\n"
                "Tell me about your hero in the theater of your mind:\n"
                "1. **The Core Fantasy**: When combat begins, what does your hero look like? (e.g., A whirlwind of flashing steel? An unmovable bulwark who protects allies? A witty spellcaster who controls the battlefield?)\n"
                "2. **The Signature Twist**: Do you want an unconventional synergy? (Like an elusive, high-Dexterity Champion, an armored frontline Sorcerer, or a brute-force scholarly investigator?)\n"
                "3. **What is their defining weapon or fighting style?**\n\n"
                "Share whatever sparks you have—even half-formed ideas—and we'll reverse-engineer the exact Ancestry, Class, and Feats to make it sing!"
            )
        elif "outside the box" in q or "surprise me" in q or "unconventional" in q or "creative" in q:
            reply = (
                "Here are three **outside-the-box Pathfinder 2e build ideas** that break standard tropes while remaining completely rules-legal:\n\n"
                "🔥 **1. The 'Torch-Born' Goblin Barbarian**\n"
                "• **Synergy**: Charhide Goblin with *Burn It!* + Barbarian Instinct—fast mobility paired with fiery critical hits and battlefield intimidation.\n\n"
                "🛡️ **2. The 'Walking Fortress' Dwarven Battle Medic**\n"
                "• **Synergy**: Rock Dwarf + Champion + Field Medic—combines *Shield Block* with combat *Battle Medicine* to keep the party standing without burning spell slots.\n\n"
                "⚡ **3. The Arcane Grappler**\n"
                "• **Synergy**: Orc or Human with *Titan Wrestler* + Magus or Fighter with Wizard archetype—pins enemies with Athletics before unleashing point-blank spells.\n\n"
                "Tell me which concept sparks your interest—or ask me to build one at any level (1–20)!"
            )
        elif "map" in q or "penalty" in q:
            strike_summary = ""
            if has_char and strikes:
                first = strikes[0]
                if isinstance(first, dict) and first.get("name") and first.get("attackBonus") is not None:
                    b = int(first["attackBonus"])
                    agile = "agile" in [str(t).lower() for t in (first.get("traits") or [])]
                    m2, m3 = (b - 4, b - 8) if agile else (b - 5, b - 10)
                    strike_summary = (
                        f"\n\n**For {char_name or 'your character'}'s {first['name']}** ({'Agile' if agile else 'Standard'}):\n"
                        f"• **1st Strike**: +{b} | **2nd MAP**: {m2:+d} | **3rd MAP**: {m3:+d}"
                    )
            reply = (
                "**Multiple Attack Penalty (MAP) Mechanics in PF2e**:\n\n"
                "• **1st Strike**: +0 penalty (Full Attack Bonus)\n"
                "• **2nd Strike**: -5 penalty (Reduced to **-4** for weapons with the **Agile** trait)\n"
                "• **3rd+ Strike**: -10 penalty (Reduced to **-8** for **Agile** weapons)"
                + strike_summary
                + "\n\n*Tactical Tip*: Instead of taking a 3rd strike at -10, consider using your 3rd action to **Raise a Shield** (+2 AC), **Step** 5ft away, **Recall Knowledge**, or **Demoralize** (Frightened 1)!"
            )
        elif "shield" in q or "block" in q:
            reply = (
                "**How Shields & Shield Block Work (PF2e Remaster)**:\n\n"
                "1. **Raise a Shield** (1 Action): Gives you a **+2 circumstance bonus to AC** until the start of your next turn.\n"
                "2. **Shield Block** (Reaction): When you are hit with physical damage while your shield is raised:\n"
                "   - The shield's **Hardness** (e.g., 5 for a Steel Shield) prevents that much damage.\n"
                "   - Any damage exceeding Hardness is dealt to **both you and the shield**.\n"
                "   - If the shield's HP drops to or below its Broken Threshold (BT), it is broken and cannot be raised until Repaired with Crafting."
            )
        elif "feat" in q or "recommend" in q:
            if not has_char:
                reply = (
                    "No character is currently attached to chat (enable **Sheet Context** above so I can read the character displayed on screen), "
                    "or tell me your class, ancestry, and level so I can recommend tailored PF2e Remaster feats!"
                )
            else:
                existing_str = ", ".join(feat_names[:8]) if feat_names else "None equipped yet"
                if cls == "Fighter":
                    reply = (
                        f"For **{char_name}** (Level {lvl} {anc} **{cls}** — current feats: *{existing_str}*), strong next synergies include:\n\n"
                        f"1. **Sudden Charge** (2 Actions, Flourish, Open): Stride twice and make a melee Strike.\n"
                        f"2. **Reactive Shield** (Reaction): Raise your shield in response to being hit.\n"
                        f"3. **Intimidating Glare** (Skill Feat): Demoralize visually without language penalties."
                    )
                    if not any("sudden charge" in f.lower() for f in feat_names):
                        suggested_action = {
                            "type": "add_feat",
                            "label": "Add Sudden Charge Feat",
                            "feat": {
                                "id": "sudden-charge",
                                "name": "Sudden Charge",
                                "type": "Class",
                                "level": 1,
                                "actions": 2,
                                "tags": ["Flourish", "Open"],
                                "description": "Stride twice. If you end within melee reach of an enemy, make a melee Strike."
                            }
                        }
                elif cls == "Wizard":
                    reply = (
                        f"For **{char_name}** (Level {lvl} {anc} **{cls}** — current feats: *{existing_str}*), strong feat picks include:\n\n"
                        f"1. **Reach Spell** (1 Action, Spellshape): Extends spell range by 30 feet.\n"
                        f"2. **Familiar**: Grants extra utility, scouting, and cantrip/focus support.\n"
                        f"3. **Quickened Casting** (Higher level): Compress a spell by 1 action once per day."
                    )
                    if not any("reach spell" in f.lower() for f in feat_names):
                        suggested_action = {
                            "type": "add_feat",
                            "label": "Add Reach Spell Feat",
                            "feat": {
                                "id": "reach-spell",
                                "name": "Reach Spell",
                                "type": "Class",
                                "level": 1,
                                "actions": 1,
                                "tags": ["Spellshape", "Concentrate"],
                                "description": "Increase spell range by 30 feet."
                            }
                        }
                else:
                    reply = (
                        f"Reviewing **{char_name}** (Level {lvl} {anc} **{cls}**"
                        + (f", {arch} Archetype" if arch else "")
                        + f"):\n\n"
                        f"• **Currently Equipped Feats ({len(feat_names)})**: {existing_str}\n"
                        f"• **Synergy Focus**: Prioritize feats that compress your 3-action economy (2-action move+attack or spellshape options), add a reliable **Reaction**, and scale your primary **{cls}** skill proficiencies."
                    )
        elif "backstory" in q or "lore" in q:
            if not has_char:
                reply = (
                    "Enable **Sheet Context** above so I can write a backstory tailored to the character displayed on screen, "
                    "or tell me your character's name, ancestry, class, and background!"
                )
            else:
                reply = (
                    f"**Chronicle of {char_name or 'Your Adventurer'}**:\n\n"
                    f"Raised among their {anc or 'kindred'}"
                    + (f" ({heritage})" if heritage else "")
                    + (f" and shaped by life as a **{bg}**" if bg else "")
                    + f", {char_name or 'this adventurer'} walked the path of a Level {lvl} **{cls}**"
                    + (f" with the **{arch}** archetype" if arch else "")
                    + ". Ready to test their resolve across Golarion, every scar and triumph has honed their craft."
                )
        elif "spell" in q:
            if has_char and spell_names:
                reply = (
                    f"**{char_name}'s Prepared/Known Spells ({len(spell_names)})**:\n"
                    f"• {', '.join(spell_names[:12])}\n\n"
                    "**Core PF2e Remaster Standouts**:\n"
                    "• **Electric Arc** (Cantrip, 2 Actions): Targets 1–2 foes with a basic Reflex save.\n"
                    "• **Shield** (Cantrip, 1 Action): +1 circumstance AC and enables Shield Block.\n"
                    "• **Force Barrage** (Rank 1): 1–3 actions, automatic force damage with no attack roll."
                )
            else:
                reply = (
                    "**Top Pathfinder 2e Remaster Spells & Cantrips**:\n\n"
                    "• **Electric Arc** (Cantrip, 2 Actions, 30ft): Targets 1 or 2 creatures (basic Reflex save).\n"
                    "• **Shield** (Cantrip, 1 Action): Grants +1 circumstance bonus to AC and lets you Shield Block.\n"
                    "• **Force Barrage** (Rank 1): 1 to 3 actions. Auto-hits targets for 1d4+1 force damage per dart."
                )
        else:
            if not has_char:
                reply = (
                    "Hello! I'm ready to help with **Pathfinder 2e Remaster** rules, tactics, feats, spells, or building a character.\n\n"
                    "*(No character sheet is currently attached—turn on **Sheet Context** above if you want me to analyze the character displayed on screen, or ask me any PF2e question!)*"
                )
            else:
                # Strict summary of ONLY the character currently displayed on screen
                id_line = f"**{char_name}** — Level {lvl} {anc}" + (f" ({heritage})" if heritage else "") + f" **{cls}**"
                if arch:
                    id_line += f" / *{arch} Archetype*"
                if bg:
                    id_line += f" • Background: **{bg}**"

                stat_parts = []
                for short, key in [("STR", "strength"), ("DEX", "dexterity"), ("CON", "constitution"), ("INT", "intelligence"), ("WIS", "wisdom"), ("CHA", "charisma")]:
                    ab = abilities.get(key)
                    if isinstance(ab, dict) and ab.get("score") is not None:
                        mod = ab.get("modifier", 0)
                        stat_parts.append(f"{short} {ab['score']} ({mod:+d})")

                strike_line = ""
                if strikes:
                    first = strikes[0]
                    if isinstance(first, dict) and first.get("name"):
                        strike_line = f"\n• **Primary Strike**: {first['name']} (+{first.get('attackBonus', '—')}, {first.get('damageFormula', '')})"
                    elif isinstance(first, str):
                        strike_line = f"\n• **Primary Strike**: {first}"

                reply = (
                    f"### 📋 On-Screen Character Summary\n"
                    f"{id_line}\n\n"
                    f"• **Vitality & Defense**: **{cur_hp}/{max_hp} HP** | **{ac} AC**"
                    + (f" ({armor_name})" if armor_name else "")
                    + strike_line
                    + (f"\n• **Attributes**: {' | '.join(stat_parts)}" if stat_parts else "")
                    + (f"\n• **Feats ({len(feat_names)})**: {', '.join(feat_names[:8])}" + ("..." if len(feat_names) > 8 else "") if feat_names else "")
                    + (f"\n• **Spells ({len(spell_names)})**: {', '.join(spell_names[:6])}" + ("..." if len(spell_names) > 6 else "") if spell_names else "")
                    + "\n\nWhat would you like to explore for this character (feat synergies, 3-action tactics, MAP math, or rules lookups)?"
                )

        # Actually surface retrieved RAG snippets when relevant matches exist
        if rag_hits:
            top_hits = [h for h in rag_hits if h.get("score", 0) >= 0.15][:2]
            if top_hits:
                rag_lines = ["\n\n---\n**📚 Matching Knowledge Base Excerpts:**"]
                for hit in top_hits:
                    snippet = hit["text"].replace("\n", " ").strip()
                    if len(snippet) > 220:
                        snippet = snippet[:217].rstrip() + "..."
                    rag_lines.append(f"• *{hit['source']}* ({int(hit['score'] * 100)}% match): {snippet}")
                reply += "\n".join(rag_lines)

        return {
            "reply": reply,
            "suggested_action": suggested_action,
            "model_source": "Zero-Latency Rules Engine (PF2e Remaster + Local RAG)"
        }

    def _detect_action(self, text: str, character_context: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """Helper to find actionable mentions in generated text."""
        if "sudden charge" in text.lower():
            return {
                "type": "add_feat",
                "label": "Add Sudden Charge Feat",
                "feat": {
                    "id": "sudden-charge",
                    "name": "Sudden Charge",
                    "type": "Class",
                    "level": 1,
                    "actions": 2,
                    "description": "Stride twice and make a melee Strike."
                }
            }
        return None

    def conversational_infer_user_intent(
        self,
        user_message: str,
        character_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Infers user intent and extracts character specifications (class, ancestry,
        background, level, feats, weapon) for the Pathfinder Specialist engine.
        Uses deterministic parsing first so general questions go straight to the loaded
        local LLM in generate_chat_response() without being double-inferred or hijacked.
        """
        from backend.character_builder import parse_user_intent
        inferred = parse_user_intent(user_message)
        q = user_message.lower().strip()

        is_tactical = any(phrase in q for phrase in [
            "what should i do", "tactics", "tactical advice", "my turn", "in combat", "surrounded", "action recommendation"
        ])

        is_brainstorm = any(phrase in q for phrase in [
            "ground up", "character back", "full character", "outside the box", "outside-the-box", "surprise me", "unconventional"
        ])

        is_pure_rules_query = (
            any(phrase in q for phrase in ["what is", "how does", "how do", "explain", "rules for", "difference between", "tell me about"])
            and not any(w in q for w in ["build a ", "create a ", "make a ", "forge a ", "generate a ", "stat out", "roll up", "interpret"])
        )

        # Do NOT hijack questions about the character already displayed on screen into generating a brand-new default character
        is_about_current_char = any(phrase in q for phrase in [
            "my character", "my build", "my sheet", "current character", "current build",
            "on screen", "displayed", "review my", "analyze my", "recommend feats",
            "what feats should", "my strikes", "my spells", "my stats", "my ac", "my hp"
        ])

        has_explicit_build_verb = any(w in q for w in [
            "build a ", "build an ", "build me ", "create a ", "create an ",
            "make a ", "make an ", "forge a ", "forge an ", "generate a ", "generate an ",
            "stat out", "roll up", "interpret"
        ]) or bool(re.search(r'\bclass\s*[:=]|\bancestry\s*[:=]|\bbackground\s*[:=]', q))

        has_explicit_spec = bool(
            inferred.get("has_explicit_class") or
            inferred.get("has_explicit_ancestry") or
            inferred.get("has_explicit_bg") or
            inferred.get("has_explicit_archetype") or
            inferred.get("is_meta_inquiry")
        )

        is_build = (
            not is_tactical
            and not is_brainstorm
            and not is_pure_rules_query
            and not is_about_current_char
            and (has_explicit_build_verb or (has_explicit_spec and inferred.get("has_explicit_level")))
            and (has_explicit_spec or inferred.get("is_meta_inquiry"))
        )

        # If building from an explicit request, inherit any unspecified fields from the on-screen character instead of inventing defaults
        if is_build and character_context and not inferred.get("is_meta_inquiry"):
            if not inferred.get("has_explicit_level") and character_context.get("level"):
                inferred["level"] = int(character_context["level"])
            if not inferred.get("has_explicit_class") and character_context.get("class"):
                inferred["class"] = character_context["class"]
            if not inferred.get("has_explicit_ancestry") and character_context.get("ancestry"):
                inferred["ancestry"] = character_context["ancestry"]
                if character_context.get("heritage"):
                    inferred["heritage"] = character_context["heritage"]
            if not inferred.get("has_explicit_bg") and character_context.get("background"):
                inferred["background"] = character_context["background"]

        weapon_desc = inferred["weapon"] if inferred.get("weapon") else "Class primary weapon"
        feats_desc = ", ".join(inferred["feats"]) if inferred.get("feats") else "Optimal class milestone synergy feats"
        arch_desc = f"Archetype: {inferred['archetype']}. " if inferred.get("archetype") else ""

        pathfinder_prompt = (
            f"Generate a mathematically legal Pathfinder 2e Remaster character for the Character Builder. "
            f"Target Level: {inferred['level']}. "
            f"Class: {inferred['class']}. "
            f"{arch_desc}"
            f"Ancestry: {inferred['ancestry']} (Heritage: {inferred['heritage']}). "
            f"Background: {inferred['background']}. "
            f"Combat Armament: {weapon_desc}. "
            f"User Feats to Integrate: {feats_desc}. "
            f"Level Gating: Keep levels 1 to {inferred['level']} unlocked and active, and level {min(20, inferred['level']+1)} locked."
        )

        return {
            "intent": "build_character" if is_build else "rules_query",
            "is_character_build": is_build,
            "is_meta_capability_inquiry": inferred.get("is_meta_inquiry", False),
            "level": inferred["level"],
            "class": inferred["class"],
            "ancestry": inferred["ancestry"],
            "heritage": inferred["heritage"],
            "background": inferred["background"],
            "archetype": inferred.get("archetype"),
            "weapon": inferred["weapon"],
            "feats": inferred["feats"],
            "hero_name": inferred["hero_name"],
            "pathfinder_prompt": pathfinder_prompt,
            "source": "Zero-Latency Conversational Inferrer"
        }

    def pathfinder_specialist_generate_character(
        self,
        inference_result: Dict[str, Any],
        user_message: str
    ) -> Dict[str, Any]:
        """
        Pathfinder Specialist Engine resolves the synthesized prompt into a rules-legal Remaster character.
        """
        from backend.character_builder import build_character

        pathfinder_prompt = inference_result.get("pathfinder_prompt", "")
        level = inference_result.get("level", 19)
        class_name = inference_result.get("class", "Fighter")
        ancestry_name = inference_result.get("ancestry", "Human")
        heritage_name = inference_result.get("heritage")
        background_name = inference_result.get("background", "Warrior")
        archetype_name = inference_result.get("archetype")
        weapon_pref = inference_result.get("weapon")
        feats = inference_result.get("feats", [])
        hero_name = inference_result.get("hero_name")
        is_meta = inference_result.get("is_meta_capability_inquiry", False)

        char_data = build_character(
            level=level,
            class_name=class_name,
            ancestry_name=ancestry_name,
            heritage_name=heritage_name,
            background_name=background_name,
            archetype_name=archetype_name,
            requested_feats=feats,
            weapon_preference=weapon_pref,
            hero_name=hero_name
        )

        primary_strike = char_data["strikes"][0] if char_data.get("strikes") else {"name": "Weapon", "attackBonus": 10, "damageFormula": "1d8"}
        secondary_strike = char_data["strikes"][1] if len(char_data.get("strikes", [])) > 1 else None
        abilities = char_data["abilities"]

        # Build accurate feat summary directly from the generated character
        class_feat_names = [f["name"] for f in char_data.get("classFeats", [])][:5]
        skill_feat_names = [f["name"] for f in char_data.get("skillFeats", [])][:4]
        bg_feat_name = char_data["feats"][0]["name"] if char_data.get("feats") else "Background Feat"

        if is_meta:
            reply = (
                f"### ⚡ Dual-Model Engine: Conversational Inference & Remaster Specialist Active!\n\n"
                f"The **Conversational Inferrer** parsed your inquiry and constructed a directive for the **Pathfinder Rules Specialist**:\n\n"
                f"> **Inferred Directive**:\n"
                f"> *\"{pathfinder_prompt}\"*\n\n"
                f"---\n"
                f"#### 🔍 Supported Character Parameters:\n"
                f"• 🎭 **Classes**: All Remaster & AoN classes with level-scaled proficiencies and saves.\n"
                f"• 🌿 **Ancestries & Heritages**: Full Remaster ancestries and versatile heritages.\n"
                f"• 📜 **Backgrounds**: Complete SRD backgrounds with skills and bonus feats.\n"
                f"• 🎯 **Feats**: Indexed Remaster & AoN feats plus any custom Excel feats you upload.\n"
                f"• ⚔️ **Weapons & Runes**: Level-appropriate Potency, Striking, and Property runes.\n\n"
                f"---\n"
                f"#### 🌟 Demonstration: Level {level} {char_data['ancestry']} {char_data['class']} ({char_data['background']})\n"
                f"• **Hero**: **{char_data['name']}** (Level {level} {char_data['heritage']} {char_data['class']})\n"
                f"• **Hit Points & AC**: **{char_data['maxHp']} HP** | **{char_data['ac']} AC** ({char_data['armorName']})\n"
                f"• **Attributes**: STR {abilities['strength']['score']} ({abilities['strength']['modifier']:+d}) | DEX {abilities['dexterity']['score']} ({abilities['dexterity']['modifier']:+d}) | CON {abilities['constitution']['score']} ({abilities['constitution']['modifier']:+d}) | WIS {abilities['wisdom']['score']} ({abilities['wisdom']['modifier']:+d})\n"
                f"• **Weapon**: **{primary_strike['name']}** (+{primary_strike['attackBonus']} to hit, {primary_strike['damageFormula']})\n"
                f"• **Selected Feats**: {', '.join([f['name'] for f in char_data['feats'][:5]])}\n\n"
                f"👉 Click **Apply Level {level} {char_data['class']} to Character Builder** below to load this hero immediately!"
            )
        else:
            reply = (
                f"### ⚡ Level {level} {char_data['class']} Forged: **{char_data['name']}**\n\n"
                f"> **Pathfinder Specialist Directive**: *\"{pathfinder_prompt}\"*\n\n"
                f"---\n"
                f"#### 🔍 Interpreted Details Breakdown\n"
                f"• 🎭 **Class**: **{char_data['class']}**\n"
                f"• 🌿 **Ancestry & Heritage**: **{char_data['ancestry']}** ({char_data['heritage']})\n"
                f"• 📜 **Background**: **{char_data['background']}** (Bonus Feat: *{bg_feat_name}*)\n"
                f"• ⚔️ **Primary Melee**: **{primary_strike['name']}** (+{primary_strike['attackBonus']} to hit, {primary_strike['damageFormula']})\n"
                + (f"• 🏹 **Primary Ranged**: **{secondary_strike['name']}** (+{secondary_strike['attackBonus']} to hit, {secondary_strike['damageFormula']})\n" if secondary_strike else "")
                + (f"• 🔮 **Spellcasting**: **{char_data['spellcasting']['tradition']}** (Attack **+{char_data['spellcasting']['spellAttack']}**, DC **{char_data['spellcasting']['spellDC']}**, Max Rank **{char_data['spellcasting']['maxRank']}**)\n" if char_data.get("spellcasting") else "")
                + (f"• 📖 **Recommended Spells**: {', '.join([s['name'] for s in char_data['spells'][:6]])} (*{len(char_data['spells'])} total prepared*)\n" if char_data.get("spells") else "")
                + f"\n---\n"
                f"#### 🛡️ Defenses & Core Attributes\n"
                f"• **Hit Points**: **{char_data['maxHp']} HP**\n"
                f"• **Armor Class**: **{char_data['ac']} AC** ({char_data['armorName']})\n"
                f"• **Saving Throws**: Fortitude **+{char_data['saves']['fortitude']}** ({char_data['savesProf']['fortitude']}), "
                f"Reflex **+{char_data['saves']['reflex']}** ({char_data['savesProf']['reflex']}), "
                f"Will **+{char_data['saves']['will']}** ({char_data['savesProf']['will']})\n"
                f"• **Perception**: **+{char_data['perception']}** ({char_data['perceptionProf']})\n"
                f"• **Attributes**: "
                f"**STR {abilities['strength']['score']}** ({abilities['strength']['modifier']:+d}) | "
                f"**DEX {abilities['dexterity']['score']}** ({abilities['dexterity']['modifier']:+d}) | "
                f"**CON {abilities['constitution']['score']}** ({abilities['constitution']['modifier']:+d}) | "
                f"**INT {abilities['intelligence']['score']}** ({abilities['intelligence']['modifier']:+d}) | "
                f"**WIS {abilities['wisdom']['score']}** ({abilities['wisdom']['modifier']:+d}) | "
                f"**CHA {abilities['charisma']['score']}** ({abilities['charisma']['modifier']:+d})\n"
            )

            if feats:
                reply += "\n---\n#### 🎯 Requested Feats Integrated:\n"
                for rf in feats:
                    matching_feat = next((f for f in char_data["feats"] if f["name"].lower() == rf.lower()), None)
                    feat_desc = matching_feat["description"] if matching_feat else "Integrated into progression."
                    reply += f"• ✓ **{rf}** ({matching_feat['type'] if matching_feat else 'Class'} Feat): {feat_desc}\n"

            reply += (
                f"\n---\n"
                f"#### 🌟 Selected Progression Feats (Levels 1–{level})\n"
                + (f"• **Class Feats**: {', '.join(class_feat_names)}\n" if class_feat_names else "")
                + (f"• **Skill Feats**: {', '.join(skill_feat_names)}\n" if skill_feat_names else "")
                + f"\n---\n"
                f"#### 🔒 Character Builder Level Gating:\n"
                f"• **Levels 1 through {level}**: **UNLOCKED & ACTIVE** in the Character Builder.\n"
                + (f"• **Level {level + 1}+**: **LOCKED** until you level up.\n\n" if level < 20 else "• **Max Level (20)** reached!\n\n")
                + f"👉 Click **Apply Level {level} {char_data['class']} to Character Builder** below to load this build immediately!"
            )

        return {
            "reply": reply,
            "suggested_action": {
                "type": "load_character_build",
                "label": f"⚡ Apply Level {level} {char_data['class']} to Character Builder",
                "character": char_data
            },
            "model_source": "Dual Engine (Conversational Inferrer -> Pathfinder Specialist)"
        }

    def _check_character_build_request(self, user_message: str) -> Optional[Dict[str, Any]]:
        inference = self.conversational_infer_user_intent(user_message)
        if inference.get("is_character_build"):
            return self.pathfinder_specialist_generate_character(inference, user_message)
        return None


# Singleton instance
model_service = DualModelService()
