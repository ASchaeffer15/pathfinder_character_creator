"""
Pathfinder AI & Llama 3.2 Dual-Model Service
Pairs bartowski/Llama-3.2-3B-Instruct-GGUF (Conversational & Creative Co-Pilot)
with mradermacher/PathfinderAI-GGUF & RAG Rules Engine (PF2e Specialist).

Runs instantaneously in Standard Mode without requiring PyTorch, Transformers, or a GPU.
Optionally accelerates local GGUF inference via llama-cpp-python (recommended) or
Hugging Face Transformers + PyTorch when installed via requirements-ai.txt.
"""

import gc
import json
import os
import re
import shutil
import sys
import threading
from typing import Dict, Any, Optional, List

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
        self.cuda_available = bool(torch is not None and torch.cuda.is_available())
        self.device_name = torch.cuda.get_device_name(0) if self.cuda_available else "CPU"
        self.vram_total_gb = (
            round(torch.cuda.get_device_properties(0).total_memory / (1024**3), 2)
            if self.cuda_available else 0.0
        )

        # Persist storage configuration in data/ (not inside source code directory)
        os.makedirs(DATA_DIR, exist_ok=True)
        self.config_path = os.path.join(DATA_DIR, "storage_config.json")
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
        self.active_model_instance = None
        self.active_tokenizer = None
        self.loaded_repo_id = None
        self.loaded_gguf_file = None
        self.verification_info = None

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
        if self.cuda_available and torch is not None:
            try:
                free_bytes, _ = torch.cuda.mem_get_info()
                vram_free_gb = round(free_bytes / (1024**3), 2)
            except Exception:
                vram_free_gb = self.vram_total_gb

        with self._lock:
            is_loaded = self.active_model_instance is not None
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
                "active_model": self.loaded_gguf_file if is_loaded else None,
                "is_model_loaded": is_loaded,
                "cuda_available": self.cuda_available,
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
                    "status": f"Verified in storage ({size_gb} GB in {self.storage_dir}). Skipping download."
                })
                return info

            api = HfApi()
            repo_info = api.repo_info(repo_id=repo_id, files_metadata=True)
            target_sibling = next((s for s in (repo_info.siblings or []) if s.rfilename == filename), None)

            if target_sibling and target_sibling.size:
                size_bytes = target_sibling.size
                size_gb = round(size_bytes / (1024**3), 2)
                info["file_size_gb"] = size_gb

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
        with self._lock:
            if self.loading:
                return False
            self.loading = True
            self.status = "loading"
            self.status_message = f"Verifying file integrity for {gguf_filename} ({repo_id})..."

        def _worker():
            try:
                print(f"[*] {self.status_message}", flush=True)
                verify_res = self.verify_download(repo_id, gguf_filename)
                with self._lock:
                    self.verification_info = verify_res
                print(f"[+] Verification result: {verify_res['status']}", flush=True)

                if not verify_res.get("verified", True):
                    with self._lock:
                        self.status = "error"
                        self.status_message = f"Verification failed: {verify_res.get('status')}"
                    return

                try:
                    from huggingface_hub import hf_hub_download
                except ImportError:
                    with self._lock:
                        self.status = "error"
                        self.status_message = "Optional AI packages not installed. Run: pip install -r requirements-ai.txt"
                    return

                model_path = hf_hub_download(
                    repo_id=repo_id,
                    filename=gguf_filename,
                    cache_dir=self.storage_dir
                )
                print(f"[+] Verified model file path: {model_path}", flush=True)

                # Preferred path: true quantized GGUF inference via llama-cpp-python
                try:
                    from llama_cpp import Llama
                    with self._lock:
                        self.status_message = f"Loading {gguf_filename} via llama-cpp-python on {self.device_name}..."
                    n_gpu_layers = -1 if self.cuda_available else 0
                    llm = Llama(
                        model_path=model_path,
                        n_gpu_layers=n_gpu_layers,
                        n_ctx=4096,
                        verbose=False
                    )
                    with self._lock:
                        self.active_model_instance = llm
                        self.active_tokenizer = None
                        self.loaded_repo_id = repo_id
                        self.loaded_gguf_file = gguf_filename
                        self.status = "loaded_gpu" if self.cuda_available else "loaded_cpu"
                        self.status_message = f"Model {gguf_filename} active via llama.cpp on {self.device_name}."
                    print(f"[+] {self.status_message}", flush=True)
                    return
                except ImportError:
                    pass

                # Fallback path: Hugging Face Transformers + PyTorch + gguf
                if torch is None:
                    with self._lock:
                        self.status = "error"
                        self.status_message = (
                            "Neither llama-cpp-python nor PyTorch/Transformers is installed. "
                            "Install optional local LLM support with: pip install -r requirements-ai.txt"
                        )
                    return

                try:
                    import gguf  # noqa: F401
                    from transformers import AutoModelForCausalLM, AutoTokenizer
                except ImportError as imp_err:
                    with self._lock:
                        self.status = "error"
                        self.status_message = (
                            f"Missing optional LLM dependency ({imp_err.name}). "
                            "Run: pip install -r requirements-ai.txt"
                        )
                    return

                with self._lock:
                    self.status_message = f"Loading {gguf_filename} onto {self.device_name} via Transformers..."
                device = "cuda" if self.cuda_available else "cpu"
                print(f"[*] Loading model on device: {device} (storage: {self.storage_dir})...", flush=True)

                model = AutoModelForCausalLM.from_pretrained(
                    repo_id,
                    gguf_file=gguf_filename,
                    cache_dir=self.storage_dir,
                    device_map="auto" if self.cuda_available else "cpu",
                    torch_dtype=torch.float16 if self.cuda_available else "auto",
                    low_cpu_mem_usage=True
                )

                try:
                    tok = AutoTokenizer.from_pretrained(
                        repo_id,
                        gguf_file=gguf_filename,
                        cache_dir=self.storage_dir
                    )
                except Exception:
                    tok = None

                with self._lock:
                    self.active_model_instance = model
                    self.active_tokenizer = tok
                    self.loaded_repo_id = repo_id
                    self.loaded_gguf_file = gguf_filename
                    self.status = "loaded_gpu" if self.cuda_available else "loaded_cpu"
                    self.status_message = f"Model {gguf_filename} verified and active on {self.device_name}."
                print(f"[+] {self.status_message}", flush=True)

            except Exception as e:
                print(f"[!] Error loading model: {e}", flush=True)
                with self._lock:
                    self.status = "error"
                    self.status_message = f"Notice: {str(e)[:180]}. Operating via Zero-Latency Rules Engine."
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
            self.status = "ready_gpu" if self.cuda_available else "ready_cpu"
            self.status_message = f"Model offloaded from {self.device_name}. Operating in Zero-Latency Rules Engine mode."

        gc.collect()
        if torch is not None and torch.cuda.is_available():
            torch.cuda.empty_cache()

        print(f"[+] {self.status_message}", flush=True)
        return {"success": True, "status": self.get_system_status()}

    def _run_active_llm(self, prompt: str, max_tokens: int = 450, deterministic: bool = False) -> Optional[str]:
        """Thread-safely invokes the loaded local LLM if present."""
        with self._lock:
            model = self.active_model_instance
            tokenizer = self.active_tokenizer

        if model is None:
            return None

        if hasattr(model, "create_completion"):
            output = model.create_completion(
                prompt=prompt,
                max_tokens=max_tokens,
                temperature=0.0 if deterministic else 0.7,
                stop=["<|eot_id|>", "<|end_of_text|>"]
            )
            return output["choices"][0]["text"].strip()

        if hasattr(model, "generate") and tokenizer is not None and torch is not None:
            inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
            gen_kwargs: Dict[str, Any] = {
                "max_new_tokens": max_tokens,
                "do_sample": not deterministic,
                "pad_token_id": tokenizer.eos_token_id,
            }
            if not deterministic:
                gen_kwargs["temperature"] = 0.7
            with torch.no_grad():
                outputs = model.generate(**inputs, **gen_kwargs)
            return tokenizer.decode(outputs[0][inputs.input_ids.shape[1]:], skip_special_tokens=True).strip()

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
            abilities = character_context.get("abilities", {})
            feat_names = _extract_item_names(character_context.get("feats", []))
            strike_names = _extract_item_names(character_context.get("strikes", []))
            char_desc = (
                f"CHARACTER SHEET CONTEXT:\n"
                f"- Name: {character_context.get('name')}\n"
                f"- Level: {character_context.get('level')} {character_context.get('ancestry')} ({character_context.get('heritage')}) {character_context.get('class')}\n"
                f"- Background: {character_context.get('background')}\n"
                f"- HP: {character_context.get('currentHp')}/{character_context.get('maxHp')}, AC: {character_context.get('ac')}\n"
                f"- Ability Scores: STR {abilities.get('strength', {}).get('score')}, DEX {abilities.get('dexterity', {}).get('score')}, CON {abilities.get('constitution', {}).get('score')}, INT {abilities.get('intelligence', {}).get('score')}, WIS {abilities.get('wisdom', {}).get('score')}, CHA {abilities.get('charisma', {}).get('score')}\n"
                f"- Feats: {', '.join(feat_names)}\n"
                f"- Strikes: {', '.join(strike_names)}\n"
            )

        persona_header = (
            custom_persona.strip() if custom_persona else
            """You are a warm, collaborative, deeply knowledgeable Pathfinder 2nd Edition (Remaster) AI companion.
You pair high-level creative enthusiasm with razor-sharp PF2e mechanical accuracy.
You love thinking outside the box—finding surprising synergies, unusual ancestry/class combinations, and clever tactical tricks.

Key Directives:
1. Ground Up vs Backwards: Help the player decide whether to build from ancestry/background up, or work backwards from a vivid hero fantasy.
2. Synergy & Tactics: Highlight clever action combinations (3-action economy), Multiple Attack Penalty (MAP) management, and weapon traits.
3. Be inspiring, articulate, warm, and mechanically precise."""
        )

        try:
            system_content = f"{persona_header}\n\n{rag_context}\n\n{char_desc}"
            prompt = (
                f"<|begin_of_text|><|start_header_id|>system<|end_header_id|>\n\n"
                f"{system_content}<|eot_id|>\n"
                f"<|start_header_id|>user<|end_header_id|>\n\n"
                f"{user_message}<|eot_id|>\n"
                f"<|start_header_id|>assistant<|end_header_id|>\n\n"
            )
            text = self._run_active_llm(prompt, max_tokens=450, deterministic=False)
            if text:
                return {
                    "reply": text,
                    "suggested_action": self._detect_action(text, character_context),
                    "model_source": f"Local LLM ({self.loaded_gguf_file} on {self.device_name})"
                }
        except Exception as e:
            print(f"[!] Error in active local LLM inference: {e}", flush=True)

        return self._rule_reasoning_engine(user_message, character_context, rag_hits)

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
        Zero-Latency PF2e reasoning engine providing outside-the-box build ideas,
        Remaster rules math, RAG citations, and interactive action triggers.
        """
        q = user_message.lower()
        cls = character_context.get("class", "Fighter") if character_context else "Fighter"
        anc = character_context.get("ancestry", "Human") if character_context else "Human"
        lvl = character_context.get("level", 1) if character_context else 1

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
                "Here are three of my favorite **outside-the-box Pathfinder 2e builds** that break standard tropes while being completely rules-legal and tactically lethal:\n\n"
                "🔥 **1. The 'Torch-Born' Goblin Barbarian**\n"
                "• **Concept**: A small, fire-obsessed terror who wields heavy martial weapons with terrifying speed.\n"
                "• **Synergy**: Charhide Goblin with *Burn It!* + Barbarian Instinct. Combine high mobility with devastating criticals and fiery battlefield intimidation.\n\n"
                "🛡️ **2. The 'Walking Fortress' Dwarven Battle Medic**\n"
                "• **Concept**: An armored juggernaut who keeps the entire squad alive under heavy fire.\n"
                "• **Synergy**: Rock Dwarf + Champion + Field Medic. Combine *Shield Block* with combat *Battle Medicine* to heal allies without spending spell slots.\n\n"
                "⚡ **3. The Arcane Grappler**\n"
                "• **Concept**: A martial caster who pins terrifying foes with wrestling holds before unleashing point-blank force bursts.\n"
                "• **Synergy**: Orc or Human with *Titan Wrestler* + Magus or Fighter with Wizard archetype.\n\n"
                "Which one of these sparks your curiosity, or would you like to invent a fresh one together?"
            )
            suggested_action = {
                "type": "add_feat",
                "label": "Add Shield Block Feat",
                "feat": {
                    "id": "shield-block",
                    "name": "Shield Block",
                    "type": "General",
                    "level": 1,
                    "description": "Trigger: While shield is raised, absorb damage with shield hardness."
                }
            }
        elif "feat" in q or "build" in q or "recommend" in q:
            if cls == "Fighter":
                reply = (
                    f"For a Level {lvl} **{cls}** ({anc}), here is a strong feat synergy:\n\n"
                    f"1. **Sudden Charge** (Class Feat, 2 Actions, [Flourish, Open]): Stride twice and make a melee Strike. This dramatically improves action economy by closing up to 50ft of distance while still attacking.\n"
                    f"2. **Natural Ambition** (Human Ancestry Feat): Grants an additional 1st-level class feat such as **Vicious Swing** or **Reactive Shield** (+2 AC as a reaction).\n"
                    f"3. **Intimidating Glare** (Skill Feat): Lets you Demoralize foes with visual cues, bypassing the auditory trait and language penalties."
                )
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
                    f"For a **Wizard** ({anc}), top priority feats include:\n\n"
                    f"1. **Reach Spell** (1 Action, Spellshape): Extends the range of your spells by 30 feet, allowing you to cast touch or short-range spells from total safety.\n"
                    f"2. **Familiar**: Provides scouting, extra cantrip preparation, and spellcaster assistance."
                )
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
                    f"For your **{cls}**, selecting feats that enhance your 3-action economy is paramount. Look for reaction feats (e.g. Nimble Dodge, Reactive Shield) and 2-action combinations that compress movement and attacks."
                )

        elif "map" in q or "penalty" in q:
            reply = (
                "**Multiple Attack Penalty (MAP) Mechanics in PF2e**:\n\n"
                "• **1st Strike**: +0 penalty (Full Attack Bonus)\n"
                "• **2nd Strike**: -5 penalty (Reduced to **-4** for weapons with the **Agile** trait like Dagger, Shortsword, or Fist)\n"
                "• **3rd+ Strike**: -10 penalty (Reduced to **-8** for **Agile** weapons)\n\n"
                "*Tactical Tip*: Rather than making a 3rd strike at -10, consider using your 3rd action to **Raise a Shield** (+2 AC), **Step** 5ft away to force the foe to spend an action Striding, or use **Demoralize** (Intimidation check to make foe Frightened 1)!"
            )

        elif "shield" in q or "block" in q:
            reply = (
                "**How Shields & Shield Block Work**:\n\n"
                "1. **Raise a Shield** (1 Action): Gives you a **+2 circumstance bonus to AC** until the start of your next turn.\n"
                "2. **Shield Block** (Reaction): When you are hit with physical damage while your shield is raised:\n"
                "   - The shield's **Hardness** (e.g., 5 for Steel Shield) prevents that much damage.\n"
                "   - Any damage exceeding Hardness is dealt to **both you and the shield**.\n"
                "   - If the shield's HP drops to its Broken Threshold (BT 10 for Steel Shield), it is broken and cannot be raised until repaired with Crafting!"
            )

        elif "backstory" in q or "lore" in q:
            name = character_context.get("name", "The Adventurer") if character_context else "The Hero"
            reply = (
                f"**Chronicle of {name}**:\n\n"
                f"Hailing from the storied lands of Golarion, {name} grew up under the ancient customs of their {anc} kin. Trained in the hard-bitten doctrine of a {character_context.get('background', 'Warrior') if character_context else 'Warrior'}, they survived grueling trials where only steel and resolve prevailed.\n\n"
                f"Now stepping into the mantle of a **{cls}**, {name} carries a weapon forged with duty, ready to carve their name into legend across dungeons, forgotten crypts, and grand citadels."
            )

        elif "spell" in q:
            reply = (
                "**Top Pathfinder 2e Spells & Cantrips**:\n\n"
                "• **Electric Arc** (Cantrip, 2 Actions, 30ft): Targets 1 or 2 creatures for 2d4 electricity damage (basic Reflex save, heightened +1d4 per rank). Widely considered the best damage cantrip in PF2e!\n"
                "• **Shield** (Cantrip, 1 Action): Grants +1 circumstance bonus to AC and lets you Shield Block even without a physical shield!\n"
                "• **Force Barrage** (Rank 1): 1 to 3 actions. Auto-hits targets without needing an attack roll or save for 1d4+1 force damage per dart."
            )

        else:
            reply = (
                f"Greetings! I have analyzed your **{cls}** ({anc}, Level {lvl}). With **{character_context.get('ac', 18) if character_context else 18} AC** and your current stat configuration, you are ready for tactical team synergy.\n\n"
                f"Would you like recommendations on:\n"
                f"• Synergistic feats for your level and class\n"
                f"• Optimizing your 4 Free Ability Boosts\n"
                f"• Weapons and equipment bulk management\n"
                f"• Generating a full character build (e.g. *'Build a Level 5 Dwarf Cleric with Field Medic background'*)"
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
        """
        try:
            system_content = (
                "You are the Conversational Co-Pilot for a Pathfinder 2e system. "
                "Analyze the user's message and determine what they want. "
                "If they want to build, create, stat out, or interpret a character, infer their parameters "
                "and build a specialized prompt for the Pathfinder Specialist.\n"
                "Respond with a JSON object:\n"
                "{\n"
                '  "intent": "build_character" | "tactical_advice" | "rules_query" | "general_chat",\n'
                '  "is_character_build": true or false,\n'
                '  "is_meta_capability_inquiry": true or false,\n'
                '  "level": <integer 1-20>,\n'
                '  "class": <inferred class name>,\n'
                '  "ancestry": <inferred ancestry name>,\n'
                '  "heritage": <inferred heritage name or null>,\n'
                '  "background": <inferred background name>,\n'
                '  "weapon": <inferred weapon or null>,\n'
                '  "feats": [<list of feat names>],\n'
                '  "hero_name": <inferred hero name or null>,\n'
                '  "pathfinder_prompt": "<A rich prompt for the Pathfinder Specialist to build this character>"\n'
                "}"
            )
            llama_prompt = (
                f"<|begin_of_text|><|start_header_id|>system<|end_header_id|>\n\n"
                f"{system_content}<|eot_id|>\n"
                f"<|start_header_id|>user<|end_header_id|>\n\n"
                f"{user_message}<|eot_id|>\n"
                f"<|start_header_id|>assistant<|end_header_id|>\n\n"
            )
            text = self._run_active_llm(llama_prompt, max_tokens=300, deterministic=True)
            if text:
                json_match = re.search(r'\{[\s\S]*\}', text)
                if json_match:
                    parsed = json.loads(json_match.group(0))
                    if isinstance(parsed, dict) and "is_character_build" in parsed:
                        parsed["source"] = f"Local LLM Inference ({self.loaded_gguf_file})"
                        return parsed
        except Exception as e:
            print(f"[*] Conversational LLM inference notice: {e}, using deterministic intent parser.")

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
            and not any(w in q for w in ["build", "character", "create", "make", "interpret", "builder", "stat out", "forge", "roll up"])
        )

        is_build = not is_tactical and not is_brainstorm and not is_pure_rules_query and (
            inferred.get("has_character_details") or
            inferred.get("is_meta_inquiry") or
            any(w in q for w in ["character", "builder", "hero", "build", "create", "make", "stat", "interpret", "forge", "roll up"])
        )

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
