# Graph Report - pathfinder_character_creator  (2026-12-23)

## Corpus Check
- 55 files · ~73,257 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 11 file(s) not represented in the graph (top: (none) 7, .bat 3, .iss 1)

## Summary
- 548 nodes · 993 edges · 26 communities (18 shown, 8 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 15 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `961c2bbf`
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
- post
- chat_with_ai
- 🚀 How to Use
- set_model_storage_config
- React + Vite
- run_local.sh
- set_compute_mode
- delete_feat
- ingest_knowledge

## God Nodes (most connected - your core abstractions)
1. `SetupForm` - 37 edges
2. `DualModelService` - 28 edges
3. `build_character()` - 21 edges
4. `App()` - 20 edges
5. `react` - 20 edges
6. `sync_pfsrd2()` - 17 edges
7. `lucide-react` - 17 edges
8. `with` - 16 edges
9. `LauncherApp` - 15 edges
10. `_worker()` - 14 edges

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

## Communities (26 total, 8 thin omitted)

### Community 0 - "App.jsx"
Cohesion: 0.06
Nodes (41): App(), getInitialTab(), initialCharacter, VALID_TABS, AIChatDrawer(), FormattedMessage(), renderInlineMarkdown(), AIStudioTab() (+33 more)

### Community 1 - "run_app.py"
Cohesion: 0.18
Nodes (6): main(), verify_security(), fine_tune_lora(), ingest_text_file(), main(), verify_requirements_file()

### Community 3 - "DualModelService"
Cohesion: 0.06
Nodes (6): DualModelService, _dir_bytes(), _worker(), _watch_disk(), _extract_item_names(), _rank_to_prof_bonus()

### Community 4 - "⚔️ Pathfinder 2e Character Forge & AI Studio"
Cohesion: 0.08
Nodes (25): 1. Custom Homebrew Feats (Using Excel or Google Sheets), 2. Custom Campaign Lore & House Rules (Plain Text Files), 📝 Adding Your Own Homebrew Feats & Campaign Lore, 🤝 Contributing, 🛠️ Developer & Technical Reference, ❓ FAQ & Troubleshooting, 🎮 How to Use the App (Feature Tour), Legal & Community Use Notices (+17 more)

### Community 5 - "model_service.py"
Cohesion: 0.08
Nodes (23): 2. Architecture Map (Core Hubs), build_character(), get_vault_feat_meta(), calculate_ability_modifier(), calculate_continuous_attribute_scores(), get_armor_details(), get_class_proficiencies(), get_equipment_and_wealth() (+15 more)

### Community 6 - "package.json"
Cohesion: 0.09
Nodes (25): dependencies, lucide-react@^1.48.0, react@^19.2.8, react-dom@^19.2.8, devDependencies, oxlint@^1.81.0, @types/react@^19.2.18, @types/react-dom@^19.2.7 (+17 more)

### Community 7 - "steps"
Cohesion: 0.06
Nodes (37): runs-on, steps, jobs, build-windows-release, publish-docker-image, name, on, push (+29 more)

### Community 8 - "LauncherApp"
Cohesion: 0.11
Nodes (3): PathfinderLauncher, PathfinderInstaller, LauncherApp

### Community 9 - "resources"
Cohesion: 0.29
Nodes (6): resources, deploy, devices, reservations, services, pathfinder-ai

### Community 10 - "AGENTS.md — AI Assistant & Developer Guide"
Cohesion: 0.33
Nodes (5): 1. Codebase Knowledge Graph (`graphify-out/`), 3. Critical Project Invariants, 4. Verification Commands, AGENTS.md — AI Assistant & Developer Guide, serve_frontend()

### Community 11 - "sync_pfsrd2.py"
Cohesion: 0.07
Nodes (25): clear_all_custom_feats(), generate_feat_template_excel(), parse_feat_excel(), _fallback_split_text(), clean_aon_text(), compile_aon(), parse_action_cost(), compile_srd() (+17 more)

### Community 14 - "BaseModel"
Cohesion: 0.20
Nodes (6): BuildCharacterRequest, generate_character_endpoint(), load_model(), ModelLoadRequest, search_knowledge(), SearchRequest

### Community 15 - "pathfinder-ai"
Cohesion: 0.11
Nodes (18): INSTALL_AI, args, context, dockerfile, interval, retries, start_period, test (+10 more)

### Community 16 - "get"
Cohesion: 0.13
Nodes (8): download_feat_template(), get_hf_token_status(), get_model_status(), get_model_storage_config(), health_check(), list_custom_feats(), list_knowledge_documents(), missing_frontend_notice()

### Community 17 - "post"
Cohesion: 0.18
Nodes (5): clear_feats(), HFTokenRequest, save_hf_token(), unload_model(), upload_feats_excel()

### Community 19 - "🚀 How to Use"
Cohesion: 0.33
Nodes (5): 1. First-Time Setup on Any Windows PC, 2. Daily Use, 🚀 How to Use, Pathfinder 2e Windows Native Installers & Launchers, 📦 What Was Created

### Community 20 - "set_model_storage_config"
Cohesion: 0.33
Nodes (3): add_security_headers(), set_model_storage_config(), StorageConfigRequest

### Community 21 - "React + Vite"
Cohesion: 0.50
Nodes (3): Expanding the Oxlint configuration, React Compiler, React + Vite

## Knowledge Gaps
- **8 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `DualModelService` connect `DualModelService` to `model_service.py`?**
  _High betweenness centrality (0.077) - this node is a cross-community bridge._
- **Should `App.jsx` be split into smaller, more focused modules?**
  _Cohesion score 0.06335403726708075 - nodes in this community are weakly interconnected._
- **Why does `build_character()` connect `model_service.py` to `DualModelService`, `api.py`, `BaseModel`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._
- **Should `SetupForm` be split into smaller, more focused modules?**
  _Cohesion score 0.12280701754385964 - nodes in this community are weakly interconnected._
- **Why does `KnowledgeService` connect `KnowledgeService` to `model_service.py`, `sync_pfsrd2.py`?**
  _High betweenness centrality (0.023) - this node is a cross-community bridge._
- **Should `DualModelService` be split into smaller, more focused modules?**
  _Cohesion score 0.05888376856118792 - nodes in this community are weakly interconnected._
- **Should `⚔️ Pathfinder 2e Character Forge & AI Studio` be split into smaller, more focused modules?**
  _Cohesion score 0.07692307692307693 - nodes in this community are weakly interconnected._