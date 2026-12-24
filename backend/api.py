"""
FastAPI Server for Pathfinder 2e Character Builder & AI Studio
Exposes endpoints for AI chat, optional local LLM management,
text-file knowledge ingestion (RAG), custom Excel feats, and serves the React UI.
"""

import os
import re
from pathlib import Path
from typing import Dict, Any, Optional, List
from fastapi import FastAPI, HTTPException, Request, Response, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field

from backend.model_service import model_service
from backend.knowledge_service import knowledge_service
from backend.database_service import (
    character_vault,
    MAX_CHARACTERS_PER_USER,
    SESSION_COOKIE_NAME,
    SESSION_DURATION_DAYS,
)

MAX_EXCEL_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
_REPO_ID_RE = re.compile(r"^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$")
_GGUF_NAME_RE = re.compile(r"^[A-Za-z0-9._-]+\.gguf$")
_LOCAL_HOSTS = {"127.0.0.1", "::1", "localhost", "testclient"}

app = FastAPI(
    title="Pathfinder 2e AI Character Forge & Studio",
    version="1.0.0",
    description="Backend API for Pathfinder 2e Character Builder, RAG Knowledge, and Optional Local LLMs"
)

# Restrict CORS to local development and optional CORS_ORIGINS env override
_default_origins = [
    "http://localhost:8000",
    "http://127.0.0.1:8000",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
_extra_origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_default_origins + _extra_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    return response


# Request Models
class ChatRequest(BaseModel):
    message: str
    character_context: Optional[Dict[str, Any]] = None
    use_rag: bool = True
    custom_persona: Optional[str] = None


class IngestRequest(BaseModel):
    title: str
    content: str
    chunk_size: int = Field(default=500, ge=50, le=10000)
    chunk_overlap: int = Field(default=50, ge=0, le=5000)


class SearchRequest(BaseModel):
    query: str
    top_k: int = Field(default=3, ge=1, le=20)


class ModelLoadRequest(BaseModel):
    repo_id: str = "bartowski/Llama-3.2-3B-Instruct-GGUF"
    gguf_filename: str = "Llama-3.2-3B-Instruct-Q4_K_M.gguf"
    device_map: str = "auto"


class TacticsRequest(BaseModel):
    scenario: str
    scenario_params: Optional[Dict[str, Any]] = None
    character_context: Optional[Dict[str, Any]] = None


class BuildCharacterRequest(BaseModel):
    level: int = Field(default=19, ge=1, le=20)
    class_name: Optional[str] = "Fighter"
    ancestry_name: Optional[str] = "Human"
    heritage_name: Optional[str] = None
    background_name: Optional[str] = None
    archetype_name: Optional[str] = None
    requested_feats: Optional[List[str]] = None
    weapon_preference: Optional[str] = None
    hero_name: Optional[str] = None


class StorageConfigRequest(BaseModel):
    storage_dir: str


class HFTokenRequest(BaseModel):
    token: str
    verify: bool = True


class ComputeModeRequest(BaseModel):
    mode: str  # "cpu", "gpu", or "auto"


class RegisterRequest(BaseModel):
    email: str
    password: str
    display_name: str = ""


class LoginRequest(BaseModel):
    email: str
    password: str


class SaveCharacterRequest(BaseModel):
    character_data: Dict[str, Any]


def _extract_session_token(request: Request) -> Optional[str]:
    cookie_tok = request.cookies.get(SESSION_COOKIE_NAME)
    if cookie_tok:
        return cookie_tok
    auth_header = request.headers.get("authorization") or ""
    if auth_header.lower().startswith("bearer "):
        return auth_header[7:].strip() or None
    return None


def _is_https_request(request: Request) -> bool:
    forwarded_proto = (request.headers.get("x-forwarded-proto") or "").lower()
    if forwarded_proto == "https":
        return True
    return request.url.scheme == "https"


def _set_session_cookie(response: Response, request: Request, raw_token: str) -> None:
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=raw_token,
        httponly=True,
        samesite="lax",
        secure=_is_https_request(request),
        max_age=SESSION_DURATION_DAYS * 86400,
        path="/",
    )


def _require_auth_user(request: Request) -> Dict[str, Any]:
    user = character_vault.get_user_by_session(_extract_session_token(request))
    if user is None:
        raise HTTPException(status_code=401, detail="Please sign in to access your saved characters.")
    return user


# API Endpoints
@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "service": "PathfinderAI & Llama 3.2 Dual-Engine Backend",
        "database_backend": character_vault.backend_label,
    }


# ------------------------------------------------------------------
# Authentication & PostgreSQL/SQLite Character Vault (Max 3 / User)
# ------------------------------------------------------------------
@app.get("/api/auth/me")
def get_current_user(request: Request):
    """Returns current signed-in user status, DB backend info, and character slot usage."""
    user = character_vault.get_user_by_session(_extract_session_token(request))
    char_count = character_vault.count_characters(user["id"]) if user else 0
    return {
        "authenticated": user is not None,
        "user": user,
        "database_backend": character_vault.backend_label,
        "max_characters": MAX_CHARACTERS_PER_USER,
        "character_count": char_count,
    }


@app.post("/api/auth/register")
def register_account(req: RegisterRequest, request: Request, response: Response):
    """Creates a new user account and starts an HttpOnly cookie session."""
    try:
        user, raw_token = character_vault.register_user(
            email=req.email,
            password=req.password,
            display_name=req.display_name,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=409, detail=str(e))

    _set_session_cookie(response, request, raw_token)
    return {
        "authenticated": True,
        "user": user,
        "database_backend": character_vault.backend_label,
        "max_characters": MAX_CHARACTERS_PER_USER,
        "character_count": 0,
    }


@app.post("/api/auth/login")
def login_account(req: LoginRequest, request: Request, response: Response):
    """Authenticates an existing user with scrypt verification and sets an HttpOnly session cookie."""
    try:
        user, raw_token = character_vault.login_user(email=req.email, password=req.password)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=401, detail=str(e))

    _set_session_cookie(response, request, raw_token)
    return {
        "authenticated": True,
        "user": user,
        "database_backend": character_vault.backend_label,
        "max_characters": MAX_CHARACTERS_PER_USER,
        "character_count": character_vault.count_characters(user["id"]),
    }


@app.post("/api/auth/logout")
def logout_account(request: Request, response: Response):
    """Revokes the active session in the database and clears the session cookie."""
    character_vault.logout_session(_extract_session_token(request))
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")
    return {"success": True, "authenticated": False}


@app.get("/api/characters")
def list_saved_characters(request: Request):
    """Lists the signed-in user's saved characters (up to 3 slots)."""
    user = _require_auth_user(request)
    chars = character_vault.list_characters(user["id"])
    return {
        "characters": chars,
        "count": len(chars),
        "limit": MAX_CHARACTERS_PER_USER,
        "remaining": max(0, MAX_CHARACTERS_PER_USER - len(chars)),
        "database_backend": character_vault.backend_label,
    }


@app.post("/api/characters", status_code=201)
def create_saved_character(req: SaveCharacterRequest, request: Request):
    """Saves a character into a new cloud slot (enforces max 3 characters per user)."""
    user = _require_auth_user(request)
    try:
        saved = character_vault.create_character(user["id"], req.character_data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except OverflowError as e:
        raise HTTPException(status_code=409, detail=str(e))

    chars = character_vault.list_characters(user["id"])
    return {
        "character": saved,
        "characters": chars,
        "count": len(chars),
        "limit": MAX_CHARACTERS_PER_USER,
        "remaining": max(0, MAX_CHARACTERS_PER_USER - len(chars)),
    }


@app.put("/api/characters/{char_id}")
def update_saved_character(char_id: str, req: SaveCharacterRequest, request: Request):
    """Updates an existing saved character slot owned by the signed-in user."""
    user = _require_auth_user(request)
    try:
        updated = character_vault.update_character(user["id"], char_id, req.character_data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))

    chars = character_vault.list_characters(user["id"])
    return {
        "character": updated,
        "characters": chars,
        "count": len(chars),
        "limit": MAX_CHARACTERS_PER_USER,
        "remaining": max(0, MAX_CHARACTERS_PER_USER - len(chars)),
    }


@app.delete("/api/characters/{char_id}")
def delete_saved_character(char_id: str, request: Request):
    """Deletes a saved character slot owned by the signed-in user."""
    user = _require_auth_user(request)
    deleted = character_vault.delete_character(user["id"], char_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Character slot not found.")

    chars = character_vault.list_characters(user["id"])
    return {
        "success": True,
        "characters": chars,
        "count": len(chars),
        "limit": MAX_CHARACTERS_PER_USER,
        "remaining": max(0, MAX_CHARACTERS_PER_USER - len(chars)),
    }


@app.get("/api/model/status")
def get_model_status():
    """Returns current model status, hardware info, GPU VRAM, and storage capacity."""
    return model_service.get_system_status()


@app.get("/api/model/storage-config")
def get_model_storage_config():
    """Returns the current model and cache storage directory configuration."""
    return model_service.get_storage_info()


@app.post("/api/model/storage-config")
def set_model_storage_config(req: StorageConfigRequest, request: Request):
    """Updates and persists the model storage directory (localhost-only unless ALLOW_REMOTE_STORAGE_CONFIG=true)."""
    client_host = request.client.host if request.client else ""
    allow_remote = os.getenv("ALLOW_REMOTE_STORAGE_CONFIG", "").lower() == "true"
    if not allow_remote and client_host not in _LOCAL_HOSTS:
        raise HTTPException(
            status_code=403,
            detail="Changing model storage path is restricted to local requests. Set ALLOW_REMOTE_STORAGE_CONFIG=true to allow remote changes."
        )
    try:
        updated_info = model_service.set_storage_dir(req.storage_dir)
        return {
            "success": True,
            "message": f"Storage directory updated to {updated_info['storage_dir']}",
            "storage_info": updated_info,
            "system_status": model_service.get_system_status()
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/model/load")
def load_model(req: ModelLoadRequest):
    """Loads optional local GGUF model in the background after validating repo and filename."""
    if not _REPO_ID_RE.match(req.repo_id or ""):
        raise HTTPException(status_code=400, detail="Invalid Hugging Face repository ID format (expected 'owner/repo').")
    if not _GGUF_NAME_RE.match(req.gguf_filename or "") or ".." in req.gguf_filename:
        raise HTTPException(status_code=400, detail="Invalid GGUF filename (must be a plain .gguf basename without path separators).")

    success = model_service.load_model_async(
        repo_id=req.repo_id,
        gguf_filename=req.gguf_filename
    )
    return {
        "success": success,
        "status": model_service.get_system_status()
    }


@app.post("/api/model/unload")
def unload_model():
    """Offloads the active model from memory and resumes Zero-Latency Rules Engine mode."""
    return model_service.unload_model()


@app.get("/api/model/hf-token")
def get_hf_token_status():
    """Returns non-sensitive Hugging Face authentication status (never exposes the raw token)."""
    return model_service.get_hf_token_status()


@app.post("/api/model/hf-token")
def save_hf_token(req: HFTokenRequest):
    """Validates, optionally verifies, and saves a Hugging Face Read Access Token for local/Docker model downloads."""
    try:
        result = model_service.set_hf_token(req.token, verify=req.verify)
        return {
            **result,
            "system_status": model_service.get_system_status(),
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save token: {e}")


@app.delete("/api/model/hf-token")
def delete_hf_token():
    """Clears the stored Hugging Face Access Token."""
    result = model_service.clear_hf_token()
    return {
        **result,
        "system_status": model_service.get_system_status(),
    }


@app.post("/api/model/compute-mode")
def set_compute_mode(req: ComputeModeRequest):
    """Switches local model execution between CPU Mode and CUDA GPU Mode."""
    try:
        return model_service.set_compute_mode(req.mode)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/chat")
def chat_with_ai(req: ChatRequest):
    """Processes a user prompt with character context and RAG knowledge."""
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    return model_service.generate_chat_response(
        user_message=req.message,
        character_context=req.character_context,
        use_rag=req.use_rag,
        custom_persona=req.custom_persona
    )


@app.post("/api/tactics/advise")
def advise_tactics(req: TacticsRequest):
    """Calculates tactical 3-action economy advice based on current character setup and scenario."""
    if not req.scenario.strip():
        raise HTTPException(status_code=400, detail="Scenario description cannot be empty.")

    return model_service.generate_tactical_advice(
        scenario=req.scenario,
        scenario_params=req.scenario_params,
        character_context=req.character_context
    )


@app.post("/api/character/generate")
@app.post("/api/character/build")
def generate_character_endpoint(req: BuildCharacterRequest):
    """Generates a complete rules-legal character for any level (1-20) for the Character Builder."""
    from backend.character_builder import build_character
    return build_character(
        level=req.level,
        class_name=req.class_name,
        ancestry_name=req.ancestry_name,
        heritage_name=req.heritage_name,
        background_name=req.background_name,
        archetype_name=req.archetype_name,
        requested_feats=req.requested_feats,
        weapon_preference=req.weapon_preference,
        hero_name=req.hero_name
    )


@app.post("/api/knowledge/ingest")
def ingest_knowledge(req: IngestRequest):
    """Chunks and indexes custom text file content into RAG memory."""
    if not req.content.strip():
        raise HTTPException(status_code=400, detail="Content cannot be empty.")
    if req.chunk_overlap >= req.chunk_size:
        raise HTTPException(status_code=400, detail="chunk_overlap must be smaller than chunk_size.")

    return knowledge_service.ingest_text(
        title=req.title,
        text=req.content,
        chunk_size=req.chunk_size,
        chunk_overlap=req.chunk_overlap
    )


@app.get("/api/knowledge/documents")
def list_knowledge_documents():
    """Returns all ingested text documents."""
    return {"documents": knowledge_service.documents}


@app.post("/api/knowledge/search")
def search_knowledge(req: SearchRequest):
    """Searches indexed chunks using lexical similarity."""
    results = knowledge_service.search_similar(req.query, top_k=req.top_k)
    return {"results": results}


# Custom Feats & Excel Import Endpoints
@app.get("/api/feats/template")
def download_feat_template():
    """Generates and serves the official Excel template (.xlsx) for custom PF2e feats."""
    from backend.feat_excel_service import generate_feat_template_excel, TEMPLATE_PATH
    if not os.path.exists(TEMPLATE_PATH):
        generate_feat_template_excel()
    return FileResponse(
        TEMPLATE_PATH,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename="Pathfinder_2e_Feats_Template.xlsx"
    )


@app.get("/api/feats/custom")
def list_custom_feats():
    """Returns all imported custom feats."""
    from backend.feat_excel_service import load_custom_feats
    return {"feats": load_custom_feats()}


@app.post("/api/feats/upload-excel")
async def upload_feats_excel(file: UploadFile = File(...)):
    """
    Parses an uploaded Excel file (.xlsx), validates the feat rows,
    persists them to custom feats storage, updates the Character Builder index,
    and ingests them into RAG memory for AI prompt synthesis.
    """
    filename = file.filename or ""
    if not filename.lower().endswith((".xlsx", ".xlsm")):
        raise HTTPException(status_code=400, detail="Please upload a valid Excel spreadsheet (.xlsx).")

    contents = await file.read(MAX_EXCEL_UPLOAD_BYTES + 1)
    if len(contents) > MAX_EXCEL_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Excel file exceeds the 10 MB upload limit.")

    from backend.feat_excel_service import parse_feat_excel, save_custom_feats
    try:
        valid_feats, warnings = parse_feat_excel(contents)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not read Excel file '{filename}': {e}")

    if not valid_feats:
        raise HTTPException(
            status_code=400,
            detail=f"No valid feats could be parsed from {filename}. " + (warnings[0] if warnings else "Check template structure.")
        )

    # 1. Save to custom feats storage
    all_custom = save_custom_feats(valid_feats)

    # 2. Ingest into RAG knowledge store
    feats_md = f"# Custom Pathfinder 2e Feats Imported from {filename}\n\n"
    for f in valid_feats:
        traits_str = ', '.join(f.get('traits', [])) if f.get('traits') else 'None'
        feats_md += (
            f"### Feat: {f['name']} (Level {f['level']} {f['type']} Feat)\n"
            f"- **Actions**: {f.get('actions', 'Passive')}\n"
            f"- **Category/Class**: {f.get('category') or 'General'}\n"
            f"- **Traits**: {traits_str}\n"
            f"- **Prerequisites**: {f.get('prerequisites') or 'None'}\n"
            f"- **Trigger/Frequency**: {f.get('trigger') or 'None'}\n"
            f"- **Rules Effect**: {f['description']}\n"
            f"- **Source**: {f.get('source', 'Excel Import')}\n\n"
        )

    knowledge_service.ingest_text(
        title=f"Custom Feats ({filename})",
        text=feats_md,
        chunk_size=500,
        chunk_overlap=50
    )

    # 3. Refresh Character Builder feat indexing
    from backend.character_builder import refresh_vault_feats
    refresh_vault_feats()

    return {
        "success": True,
        "filename": filename,
        "imported_count": len(valid_feats),
        "total_custom_count": len(all_custom),
        "feats": valid_feats,
        "all_custom_feats": all_custom,
        "warnings": warnings
    }


@app.delete("/api/feats/custom/{feat_id}")
def delete_feat(feat_id: str):
    """Deletes a custom feat by ID."""
    from backend.feat_excel_service import delete_custom_feat
    from backend.character_builder import refresh_vault_feats
    remaining = delete_custom_feat(feat_id)
    refresh_vault_feats()
    return {"success": True, "remaining_count": len(remaining), "feats": remaining}


@app.post("/api/feats/clear")
def clear_feats():
    """Clears all custom feats."""
    from backend.feat_excel_service import clear_all_custom_feats
    from backend.character_builder import refresh_vault_feats
    clear_all_custom_feats()
    refresh_vault_feats()
    return {"success": True, "remaining_count": 0, "feats": []}


# Mount Frontend static build safely (with path traversal protection & missing-build guide)
FRONTEND_DIST_PATH = Path(__file__).resolve().parent.parent / "frontend" / "dist"
FRONTEND_ASSETS_PATH = FRONTEND_DIST_PATH / "assets"

if FRONTEND_DIST_PATH.is_dir() and (FRONTEND_DIST_PATH / "index.html").is_file():
    if FRONTEND_ASSETS_PATH.is_dir():
        app.mount("/assets", StaticFiles(directory=str(FRONTEND_ASSETS_PATH)), name="assets")

    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        if full_path.startswith("api/") or full_path == "api":
            raise HTTPException(status_code=404, detail="API endpoint not found.")

        dist_root = FRONTEND_DIST_PATH.resolve()
        candidate = (dist_root / full_path.lstrip("/\\")).resolve()
        try:
            candidate.relative_to(dist_root)
        except ValueError:
            raise HTTPException(status_code=403, detail="Access denied.")

        if candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(dist_root / "index.html"))
else:
    @app.get("/")
    async def missing_frontend_notice():
        return HTMLResponse(
            status_code=503,
            content="""
            <!doctype html>
            <html>
            <head><title>Pathfinder 2e Character Forge - Frontend Build Required</title></head>
            <body style="font-family: system-ui, sans-serif; background: #0f172a; color: #f8fafc; padding: 3rem; max-width: 720px; margin: auto;">
              <h1 style="color: #f59e0b;">Frontend Build Not Found</h1>
              <p>The FastAPI backend is running, but <code>frontend/dist/index.html</code> has not been compiled yet.</p>
              <p>To build the web interface, run:</p>
              <pre style="background: #1e293b; padding: 1rem; border-radius: 8px; overflow-x: auto;">cd frontend
npm install
npm run build</pre>
              <p>Then refresh this page, or view the backend API docs at <a href="/docs" style="color: #38bdf8;">/docs</a>.</p>
            </body>
            </html>
            """
        )
