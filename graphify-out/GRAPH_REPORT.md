# Graph Report - pathfinder_character_creator  (2026-12-23)

## Corpus Check
- 59 files · ~80,080 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 12 file(s) not represented in the graph (top: (none) 7, .bat 3, .example 1)

## Summary
- 650 nodes · 1212 edges · 30 communities (20 shown, 10 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 15 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `2befb139`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- App.jsx
- sync_pfsrd2.py
- SetupForm
- DualModelService
- ⚔️ Pathfinder 2e Character Forge & AI Studio
- model_service.py
- package.json
- steps
- LauncherApp
- resources
- database_service.py
- feat_excel_service.py
- api.py
- KnowledgeService
- post
- pathfinder-ai
- get
- Setup_Prerequisites.cs
- _require_auth_user
- 🚀 How to Use
- Request
- React + Vite
- run_local.sh
- run_docker.sh
- delete_saved_character
- model_service.py
- re
- os
- test_feats_api.py
- clear_all_custom_feats

## God Nodes (most connected - your core abstractions)
1. `SetupForm` - 37 edges
2. `DualModelService` - 32 edges
3. `App()` - 22 edges
4. `build_character()` - 21 edges
5. `react` - 21 edges
6. `CharacterVaultService` - 19 edges
7. `lucide-react` - 18 edges
8. `sync_pfsrd2()` - 17 edges
9. `with` - 16 edges
10. `_worker()` - 15 edges

## Surprising Connections (you probably didn't know these)
- `2. Architecture Map (Core Hubs)` --references--> `DualModelService`  [INFERRED]
  AGENTS.md → backend/model_service.py
- `2. Architecture Map (Core Hubs)` --references--> `KnowledgeService`  [INFERRED]
  AGENTS.md → backend/knowledge_service.py
- `3. Critical Project Invariants` --references--> `serve_frontend()`  [INFERRED]
  AGENTS.md → backend/api.py
- `2. Architecture Map (Core Hubs)` --references--> `build_character()`  [INFERRED]
  AGENTS.md → backend/character_builder.py
- `2. Architecture Map (Core Hubs)` --references--> `parse_user_intent()`  [INFERRED]
  AGENTS.md → backend/character_builder.py

## Import Cycles
- None detected.

## Communities (30 total, 10 thin omitted)

### Community 0 - "App.jsx"
Cohesion: 0.05
Nodes (48): dependencies, lucide-react@^1.48.0, react@^19.2.8, react-dom@^19.2.8, App(), getInitialTab(), initialCharacter, VALID_TABS (+40 more)

### Community 1 - "sync_pfsrd2.py"
Cohesion: 0.30
Nodes (15): _append_prechunked_doc(), _build_condition_chunks(), _build_defense_gear_chunks(), _build_skill_chunks(), _build_specialization_chunks(), _build_trait_chunks(), _clean_text(), _extract_stat() (+7 more)

### Community 3 - "DualModelService"
Cohesion: 0.05
Nodes (7): _configure_hf_env(), DualModelService, _dir_bytes(), _worker(), _watch_disk(), _extract_item_names(), _rank_to_prof_bonus()

### Community 4 - "⚔️ Pathfinder 2e Character Forge & AI Studio"
Cohesion: 0.04
Nodes (47): 1. Custom Homebrew Feats (Using Excel or Google Sheets), 2. Custom Campaign Lore & House Rules (Plain Text Files), 📝 Adding Your Own Homebrew Feats & Campaign Lore, 🤝 Contributing, ⚙️ Customizing Docker Settings with `.env` (No Code Required), 🛠️ Developer & Technical Reference, ❓ FAQ & Troubleshooting, 🎮 How to Use the App (Feature Tour) (+39 more)

### Community 5 - "model_service.py"
Cohesion: 0.08
Nodes (25): 1. Codebase Knowledge Graph (`graphify-out/`), 2. Architecture Map (Core Hubs), 4. Verification Commands, AGENTS.md — AI Assistant & Developer Guide, build_character(), calculate_ability_modifier(), calculate_continuous_attribute_scores(), get_armor_details() (+17 more)

### Community 6 - "package.json"
Cohesion: 0.11
Nodes (20): devDependencies, oxlint@^1.81.0, @types/react@^19.2.18, @types/react-dom@^19.2.7, vite@^8.3.0, @vitejs/plugin-react@^6.1.1, name, private (+12 more)

### Community 7 - "steps"
Cohesion: 0.06
Nodes (37): runs-on, steps, jobs, build-windows-release, publish-docker-image, name, on, push (+29 more)

### Community 9 - "resources"
Cohesion: 0.29
Nodes (6): resources, deploy, devices, reservations, services, pathfinder-ai

### Community 10 - "database_service.py"
Cohesion: 0.14
Nodes (7): CharacterVaultService, hash_password(), _hash_token(), _iso_now(), _normalize_database_url(), _utcnow(), verify_password()

### Community 11 - "feat_excel_service.py"
Cohesion: 0.13
Nodes (8): upload_feats_excel(), get_vault_feat_meta(), refresh_aon_feats(), delete_custom_feat(), generate_feat_template_excel(), load_custom_feats(), parse_feat_excel(), save_custom_feats()

### Community 12 - "api.py"
Cohesion: 0.14
Nodes (6): chat_with_ai(), ChatRequest, ComputeModeRequest, load_model(), ModelLoadRequest, set_compute_mode()

### Community 14 - "post"
Cohesion: 0.10
Nodes (15): advise_tactics(), BuildCharacterRequest, generate_character_endpoint(), HFTokenRequest, ingest_knowledge(), IngestRequest, LoginRequest, RegisterRequest (+7 more)

### Community 15 - "pathfinder-ai"
Cohesion: 0.11
Nodes (18): INSTALL_AI, args, context, dockerfile, interval, retries, start_period, test (+10 more)

### Community 16 - "get"
Cohesion: 0.12
Nodes (10): 3. Critical Project Invariants, download_feat_template(), get_hf_token_status(), get_model_status(), get_model_storage_config(), health_check(), list_custom_feats(), list_knowledge_documents() (+2 more)

### Community 18 - "_require_auth_user"
Cohesion: 0.22
Nodes (5): create_saved_character(), list_saved_characters(), _require_auth_user(), SaveCharacterRequest, update_saved_character()

### Community 19 - "🚀 How to Use"
Cohesion: 0.33
Nodes (5): 1. First-Time Setup on Any Windows PC, 2. Daily Use, 🚀 How to Use, Pathfinder 2e Windows Native Installers & Launchers, 📦 What Was Created

### Community 20 - "Request"
Cohesion: 0.21
Nodes (8): add_security_headers(), _extract_session_token(), get_current_user(), _is_https_request(), login_account(), logout_account(), register_account(), _set_session_cookie()

### Community 21 - "React + Vite"
Cohesion: 0.50
Nodes (3): Expanding the Oxlint configuration, React Compiler, React + Vite

### Community 24 - "delete_saved_character"
Cohesion: 0.29
Nodes (3): delete_feat(), delete_hf_token(), delete_saved_character()

### Community 26 - "re"
Cohesion: 0.23
Nodes (4): clean_aon_text(), compile_aon(), parse_action_cost(), compile_srd()

## Knowledge Gaps
- **10 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `DualModelService` connect `DualModelService` to `model_service.py`, `model_service.py`?**
  _High betweenness centrality (0.081) - this node is a cross-community bridge._
- **Should `App.jsx` be split into smaller, more focused modules?**
  _Cohesion score 0.05485232067510549 - nodes in this community are weakly interconnected._
- **Why does `build_character()` connect `model_service.py` to `DualModelService`, `feat_excel_service.py`, `api.py`, `post`, `model_service.py`?**
  _High betweenness centrality (0.022) - this node is a cross-community bridge._
- **Should `SetupForm` be split into smaller, more focused modules?**
  _Cohesion score 0.12280701754385964 - nodes in this community are weakly interconnected._
- **Should `DualModelService` be split into smaller, more focused modules?**
  _Cohesion score 0.05046948356807512 - nodes in this community are weakly interconnected._
- **Should `⚔️ Pathfinder 2e Character Forge & AI Studio` be split into smaller, more focused modules?**
  _Cohesion score 0.04081632653061224 - nodes in this community are weakly interconnected._
- **Should `model_service.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08309178743961353 - nodes in this community are weakly interconnected._