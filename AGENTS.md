# AGENTS.md — AI Assistant & Developer Guide

This repository uses **Graphify** to maintain a local, zero-token code knowledge graph so AI coding assistants can navigate symbols, call paths, and module boundaries without reading the entire repository.

---

## 1. Codebase Knowledge Graph (`graphify-out/`)

Before grepping broadly or reading large files, check the prebuilt graph:

* **Architecture overview & key hubs:** Read `graphify-out/GRAPH_REPORT.md` (~6.7 KB).
* **Interactive visual map:** Open `graphify-out/graph.html` in a browser.
* **Fast CLI queries** (if `graphifyy` is installed via `pip install graphifyy`):
  ```bash
  graphify def <symbol>              # Jump straight to file:line definition
  graphify callers <symbol>          # Find all call sites
  graphify affected <symbol>         # Reverse impact analysis
  graphify query "<question>"        # BFS traversal across graphify-out/graph.json
  graphify path "<NodeA>" "<NodeB>"  # Shortest dependency path
  ```
* **Keeping the graph fresh:** After substantial code changes, re-run:
  ```bash
  graphify update .
  ```
  Excluded paths (models, raw scraper dumps, `node_modules`, compiled bundles) are configured in `.graphifyignore`.

---

## 2. Architecture Map (Core Hubs)

| Layer | Key Files | Responsibilities |
|---|---|---|
| **Server & Routing** | `run_app.py`, `backend/api.py` | FastAPI server, REST endpoints (`/api/health`, `/api/chat`, `/api/tactics/advise`, `/api/character/generate`, `/api/character/build`, `/api/feats/*`, `/api/knowledge/*`, `/api/model/*`), and safe static serving of `frontend/dist/`. |
| **PF2e Rules Engine** | `backend/character_builder.py` | Natural-language intent parser (`parse_user_intent`) and Level 1–20 Remaster character generator (`build_character`, proficiencies, runes, spells, gear, skill/ancestry/archetype feats). |
| **AI & Tactical Engine** | `backend/model_service.py` | `DualModelService`: Zero-Latency PF2e rules/tactics engine + optional thread-safe local GGUF inference (`llama-cpp-python` preferred, Transformers+`gguf` fallback). |
| **Local RAG Store** | `backend/knowledge_service.py`, `scripts/sync_pfsrd2.py` | `KnowledgeService`: Text chunking (LangChain when installed, pure-Python fallback in Standard Mode) and lexical retrieval persisted to `data/knowledge_vectors.json`; `sync_pfsrd2.py` refreshes Remaster rules on demand from `devonjones/PFSRD2-Data`. |
| **Custom Feats Excel** | `backend/feat_excel_service.py` | Generates `.xlsx` feat templates and parses uploaded spreadsheets into `data/custom_feats.json` + RAG memory. |
| **React Frontend** | `frontend/src/App.jsx`, `frontend/src/components/*`, `frontend/src/utils/pathbuilderAdapter.js` | Pathbuilder-style character sheet, Level 1–20 builder, dice parser, Pathbuilder 2e JSON adapter, AI chat drawer, tactical advisor, and custom feats/RAG studio. |
| **Windows Installers** | `installer/Setup_Prerequisites.cs`, `installer/Launch_Pathfinder.cs`, `installer/Pathfinder_Setup.iss` | Optional native Windows GUI installer, tray launcher (logs to `server.log`), and Inno Setup packaging script. |

---

## 3. Critical Project Invariants

1. **Standard Mode must remain lightweight:** Never add top-level imports of `torch`, `transformers`, `accelerate`, `gguf`, `llama_cpp`, or `langchain` in backend startup modules. Optional AI packages belong in `requirements-ai.txt` and must be imported lazily or guarded with `try/except ImportError`.
2. **Prebuilt UI (`frontend/dist/`) is tracked:** Whenever you modify `frontend/src/`, rebuild with `cd frontend && npm run build` so users without Node.js still get an up-to-date UI.
3. **No hardcoded personal hardware or paths:** Never hardcode specific GPU models, local drive letters (`D:\...`), or developer paths in backend or UI code. Always read hardware/storage details dynamically from `/api/model/status`.
4. **Security defaults:** Keep path traversal checks in `serve_frontend` (`Path.resolve().relative_to()`), upload size limits on `/api/feats/upload-excel`, and `HOST` / `PORT` environment support in `run_app.py` (Docker sets `HOST=0.0.0.0`).
5. **Do not mutate tracked `data/` in tests:** Tests that write custom feats or knowledge vectors must redirect paths into `tempfile.TemporaryDirectory()`.

---

## 4. Verification Commands

```bash
# Frontend lint & production build
cd frontend && npm run lint && npm run build

# Backend test suite (runs cleanly in Standard Mode without torch/langchain)
python -m scripts.test_parser
python -m scripts.test_builder
python -m scripts.test_feats_api
python -m scripts.test_interpret
```
