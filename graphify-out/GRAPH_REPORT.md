# Graph Report - pathfinder_character_creator  (2026-12-23)

## Corpus Check
- 56 files · ~74,204 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 12 file(s) not represented in the graph (top: (none) 7, .bat 3, .example 1)

## Summary
- 556 nodes · 1002 edges · 26 communities (17 shown, 9 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 15 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `68a9f9e5`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- App.jsx
- run_app.py
- SetupForm
- DualModelService
- ⚔️ Pathfinder 2e Character Forge & AI Studio
- model_service.py
- package.json
- steps
- LauncherApp
- resources
- AGENTS.md — AI Assistant & Developer Guide
- sync_pfsrd2.py
- api.py
- KnowledgeService
- BaseModel
- pathfinder-ai
- get
- Setup_Prerequisites.cs
- chat_with_ai
- 🚀 How to Use
- set_model_storage_config
- React + Vite
- run_local.sh
- run_docker.sh
- delete_feat
- ingest_knowledge

## God Nodes (most connected - your core abstractions)
1. `SetupForm` - 37 edges
2. `DualModelService` - 30 edges
3. `build_character()` - 21 edges
4. `App()` - 20 edges
5. `react` - 20 edges
6. `sync_pfsrd2()` - 17 edges
7. `lucide-react` - 17 edges
8. `with` - 16 edges
9. `_worker()` - 15 edges
10. `LauncherApp` - 15 edges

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

## Communities (26 total, 9 thin omitted)

### Community 0 - "App.jsx"
Cohesion: 0.06
Nodes (46): dependencies, lucide-react@^1.48.0, react@^19.2.8, react-dom@^19.2.8, App(), getInitialTab(), initialCharacter, VALID_TABS (+38 more)

### Community 1 - "run_app.py"
Cohesion: 0.23
Nodes (5): main(), verify_security(), fine_tune_lora(), ingest_text_file(), main()

### Community 3 - "DualModelService"
Cohesion: 0.05
Nodes (6): DualModelService, _dir_bytes(), _worker(), _watch_disk(), _extract_item_names(), _rank_to_prof_bonus()

### Community 4 - "⚔️ Pathfinder 2e Character Forge & AI Studio"
Cohesion: 0.07
Nodes (26): 1. Custom Homebrew Feats (Using Excel or Google Sheets), 2. Custom Campaign Lore & House Rules (Plain Text Files), 📝 Adding Your Own Homebrew Feats & Campaign Lore, 🤝 Contributing, ⚙️ Customizing Docker Settings with `.env` (No Code Required), 🛠️ Developer & Technical Reference, ❓ FAQ & Troubleshooting, 🎮 How to Use the App (Feature Tour) (+18 more)

### Community 5 - "model_service.py"
Cohesion: 0.05
Nodes (28): 2. Architecture Map (Core Hubs), upload_feats_excel(), build_character(), get_vault_feat_meta(), calculate_ability_modifier(), calculate_continuous_attribute_scores(), get_armor_details(), get_class_proficiencies() (+20 more)

### Community 6 - "package.json"
Cohesion: 0.11
Nodes (20): devDependencies, oxlint@^1.81.0, @types/react@^19.2.18, @types/react-dom@^19.2.7, vite@^8.3.0, @vitejs/plugin-react@^6.1.1, name, private (+12 more)

### Community 7 - "steps"
Cohesion: 0.06
Nodes (37): runs-on, steps, jobs, build-windows-release, publish-docker-image, name, on, push (+29 more)

### Community 9 - "resources"
Cohesion: 0.29
Nodes (6): resources, deploy, devices, reservations, services, pathfinder-ai

### Community 10 - "AGENTS.md — AI Assistant & Developer Guide"
Cohesion: 0.33
Nodes (5): 1. Codebase Knowledge Graph (`graphify-out/`), 3. Critical Project Invariants, 4. Verification Commands, AGENTS.md — AI Assistant & Developer Guide, serve_frontend()

### Community 11 - "sync_pfsrd2.py"
Cohesion: 0.13
Nodes (19): clean_aon_text(), compile_aon(), parse_action_cost(), compile_srd(), _append_prechunked_doc(), _build_condition_chunks(), _build_defense_gear_chunks(), _build_skill_chunks() (+11 more)

### Community 13 - "KnowledgeService"
Cohesion: 0.11
Nodes (3): _fallback_split_text(), KnowledgeService, create_icon()

### Community 14 - "BaseModel"
Cohesion: 0.13
Nodes (11): advise_tactics(), BuildCharacterRequest, ComputeModeRequest, generate_character_endpoint(), load_model(), ModelLoadRequest, search_knowledge(), SearchRequest (+3 more)

### Community 15 - "pathfinder-ai"
Cohesion: 0.11
Nodes (18): INSTALL_AI, args, context, dockerfile, interval, retries, start_period, test (+10 more)

### Community 16 - "get"
Cohesion: 0.13
Nodes (8): download_feat_template(), get_hf_token_status(), get_model_status(), get_model_storage_config(), health_check(), list_custom_feats(), list_knowledge_documents(), missing_frontend_notice()

### Community 19 - "🚀 How to Use"
Cohesion: 0.33
Nodes (5): 1. First-Time Setup on Any Windows PC, 2. Daily Use, 🚀 How to Use, Pathfinder 2e Windows Native Installers & Launchers, 📦 What Was Created

### Community 20 - "set_model_storage_config"
Cohesion: 0.18
Nodes (5): add_security_headers(), clear_feats(), set_model_storage_config(), StorageConfigRequest, clear_all_custom_feats()

### Community 21 - "React + Vite"
Cohesion: 0.50
Nodes (3): Expanding the Oxlint configuration, React Compiler, React + Vite

## Knowledge Gaps
- **9 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `DualModelService` connect `DualModelService` to `model_service.py`?**
  _High betweenness centrality (0.082) - this node is a cross-community bridge._
- **Should `App.jsx` be split into smaller, more focused modules?**
  _Cohesion score 0.05765765765765766 - nodes in this community are weakly interconnected._
- **Why does `build_character()` connect `model_service.py` to `DualModelService`, `api.py`, `BaseModel`?**
  _High betweenness centrality (0.024) - this node is a cross-community bridge._
- **Should `SetupForm` be split into smaller, more focused modules?**
  _Cohesion score 0.12280701754385964 - nodes in this community are weakly interconnected._
- **Why does `KnowledgeService` connect `KnowledgeService` to `model_service.py`?**
  _High betweenness centrality (0.022) - this node is a cross-community bridge._
- **Should `DualModelService` be split into smaller, more focused modules?**
  _Cohesion score 0.05472636815920398 - nodes in this community are weakly interconnected._
- **Should `⚔️ Pathfinder 2e Character Forge & AI Studio` be split into smaller, more focused modules?**
  _Cohesion score 0.07407407407407407 - nodes in this community are weakly interconnected._