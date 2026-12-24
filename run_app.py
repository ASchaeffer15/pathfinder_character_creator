"""
Main Entry Point - Run Pathfinder 2e Character Builder & AI Studio
Starts the application as a Python process.
"""

import argparse
import os
import sys
import uvicorn

# Ensure utf-8 encoding in stdout for Windows terminals
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Pin Hugging Face caches (HF_HOME, HF_HUB_CACHE, HF_XET_CACHE) to the project's models/ dir
# BEFORE uvicorn or any ML library imports huggingface_hub, preventing writes to C:\Users\<user>\.cache
_root_dir = os.path.dirname(os.path.abspath(__file__))
_default_models_dir = os.path.join(_root_dir, "models")
if not os.environ.get("HF_HOME"):
    os.makedirs(_default_models_dir, exist_ok=True)
    os.environ["HF_HOME"] = _default_models_dir
    os.environ["HF_HUB_CACHE"] = _default_models_dir
    os.environ["HUGGINGFACE_HUB_CACHE"] = _default_models_dir
    os.environ["HF_XET_CACHE"] = os.path.join(_default_models_dir, "xet")
    os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"


def verify_security():
    """Verifies pip packages for security vulnerabilities before starting."""
    print("=" * 65, flush=True)
    print("[*] PIP SECURITY AUDIT (Vulnerability Verification)...", flush=True)
    print("=" * 65, flush=True)
    try:
        from verify_packages import verify_requirements_file
        req_path = os.path.join(os.path.dirname(__file__), "requirements.txt")
        if os.path.exists(req_path):
            is_secure = verify_requirements_file(req_path)
            if not is_secure:
                print("[!] Warning: Vulnerabilities detected in requirements.txt.", flush=True)
            else:
                print("[+] Security Verification PASSED: 0 vulnerabilities found.", flush=True)
    except Exception as e:
        print(f"[*] Security check notice: {e}", flush=True)
    print("=" * 65, flush=True)


def main():
    # Automatically bind 0.0.0.0 on Render (which sets RENDER=true) or when HOST is provided
    default_host = os.getenv("HOST", "0.0.0.0" if os.getenv("RENDER") else "127.0.0.1")
    default_port = int(os.getenv("PORT", "8000"))

    parser = argparse.ArgumentParser(description="Pathfinder 2e App Launcher")
    parser.add_argument("--audit", action="store_true", help="Run full pip-audit scan on startup")
    parser.add_argument("--host", type=str, default=default_host, help="Host interface to bind (default: 127.0.0.1, or HOST env)")
    parser.add_argument("--port", type=int, default=default_port, help="Port to bind (default: 8000, or PORT env)")
    args = parser.parse_args()

    if args.audit:
        verify_security()
    else:
        print("[*] Tip: Run with --audit to execute a live pip-audit vulnerability scan.", flush=True)

    dist_index = os.path.join(os.path.dirname(__file__), "frontend", "dist", "index.html")
    if not os.path.exists(dist_index):
        print("[!] Notice: frontend/dist/index.html not found. Run 'cd frontend && npm install && npm run build' to compile the UI.", flush=True)

    display_host = "localhost" if args.host in ("127.0.0.1", "0.0.0.0") else args.host
    print("\n[+] Starting Pathfinder 2e Character Forge & AI Studio...", flush=True)
    print(f"[*] Binding {args.host}:{args.port} -> Web UI: http://{display_host}:{args.port}", flush=True)
    print("[*] Standard Mode (Zero-Latency PF2e Engine + Local RAG): Ready\n", flush=True)

    uvicorn.run("backend.api:app", host=args.host, port=args.port, reload=False, log_level="info")


if __name__ == "__main__":
    main()
