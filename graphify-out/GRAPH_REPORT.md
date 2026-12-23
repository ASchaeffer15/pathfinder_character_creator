# Graph Report - pathfinder_character_creator  (2026-12-23)

## Corpus Check
- 53 files · ~69,561 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 11 file(s) not represented in the graph (top: (none) 7, .bat 3, .iss 1)

## Summary
- 510 nodes · 914 edges · 26 communities (17 shown, 9 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 14 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `9c87160e`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- App.jsx
- delete_feat
- SetupForm
- DualModelService
- ⚔️ Pathfinder 2e Character Forge & AI Studio
- character_builder.py
- package.json
- steps
- LauncherApp
- sync_pfsrd2.py
- Setup_Prerequisites.cs
- os
- run_app.py
- KnowledgeService
- BaseModel
- pathfinder-ai
- api.py
- post
- api.py
- 🚀 How to Use
- clear_all_custom_feats
- React + Vite
- run_local.sh
- set_model_storage_config
- AGENTS.md — AI Assistant & Developer Guide
- ingest_knowledge

## God Nodes (most connected - your core abstractions)
1. `SetupForm` - 37 edges
2. `build_character()` - 21 edges
3. `App()` - 19 edges
4. `react` - 19 edges
5. `DualModelService` - 18 edges
6. `sync_pfsrd2()` - 17 edges
7. `lucide-react` - 16 edges
8. `with` - 16 edges
9. `LauncherApp` - 15 edges
10. `load_custom_feats()` - 14 edges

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
Cohesion: 0.07
Nodes (37): App(), getInitialTab(), initialCharacter, VALID_TABS, AIChatDrawer(), FormattedMessage(), generateClientCharacter(), renderInlineMarkdown() (+29 more)

### Community 3 - "DualModelService"
Cohesion: 0.10
Nodes (4): DualModelService, _worker(), _extract_item_names(), _rank_to_prof_bonus()

### Community 4 - "⚔️ Pathfinder 2e Character Forge & AI Studio"
Cohesion: 0.05
Nodes (36): 1. Application License, 1. 🛡️ Authentic Pathbuilder 2e Interface, 1. Standard Mode (Instant / Zero-Latency Engine), 2. Meta Llama 3.2 Attribution Notice, 2. Optional Local Neural LLM Mode (GGUF Models), 2. 🤖 Pathfinder AI Companion & Conversational Co-Pilot, 3. 📚 Knowledge Ingestion from Custom Text Files (LangChain RAG), 3. PathfinderAI Specialist Model License (+28 more)

### Community 5 - "character_builder.py"
Cohesion: 0.08
Nodes (24): 2. Architecture Map (Core Hubs), build_character(), get_vault_feat_meta(), calculate_ability_modifier(), calculate_continuous_attribute_scores(), get_armor_details(), get_class_proficiencies(), get_equipment_and_wealth() (+16 more)

### Community 6 - "package.json"
Cohesion: 0.09
Nodes (25): dependencies, lucide-react@^1.48.0, react@^19.2.8, react-dom@^19.2.8, devDependencies, oxlint@^1.81.0, @types/react@^19.2.18, @types/react-dom@^19.2.7 (+17 more)

### Community 7 - "steps"
Cohesion: 0.06
Nodes (37): runs-on, steps, jobs, build-windows-release, publish-docker-image, name, on, push (+29 more)

### Community 9 - "sync_pfsrd2.py"
Cohesion: 0.28
Nodes (15): _append_prechunked_doc(), _build_condition_chunks(), _build_defense_gear_chunks(), _build_skill_chunks(), _build_specialization_chunks(), _build_trait_chunks(), _clean_text(), _extract_stat() (+7 more)

### Community 11 - "os"
Cohesion: 0.08
Nodes (8): generate_feat_template_excel(), parse_feat_excel(), clean_aon_text(), compile_aon(), parse_action_cost(), compile_srd(), create_icon(), run_tests()

### Community 12 - "run_app.py"
Cohesion: 0.23
Nodes (5): main(), verify_security(), fine_tune_lora(), ingest_text_file(), main()

### Community 14 - "BaseModel"
Cohesion: 0.20
Nodes (6): advise_tactics(), BuildCharacterRequest, chat_with_ai(), ChatRequest, generate_character_endpoint(), TacticsRequest

### Community 15 - "pathfinder-ai"
Cohesion: 0.11
Nodes (18): INSTALL_AI, args, context, dockerfile, interval, retries, start_period, test (+10 more)

### Community 16 - "api.py"
Cohesion: 0.15
Nodes (7): download_feat_template(), get_model_status(), get_model_storage_config(), health_check(), list_custom_feats(), list_knowledge_documents(), missing_frontend_notice()

### Community 17 - "post"
Cohesion: 0.22
Nodes (4): search_knowledge(), SearchRequest, unload_model(), upload_feats_excel()

### Community 19 - "🚀 How to Use"
Cohesion: 0.33
Nodes (5): 1. First-Time Setup on Any Windows PC, 2. Daily Use, 🚀 How to Use, Pathfinder 2e Windows Native Installers & Launchers, 📦 What Was Created

### Community 21 - "React + Vite"
Cohesion: 0.50
Nodes (3): Expanding the Oxlint configuration, React Compiler, React + Vite

### Community 23 - "set_model_storage_config"
Cohesion: 0.33
Nodes (3): add_security_headers(), set_model_storage_config(), StorageConfigRequest

### Community 24 - "AGENTS.md — AI Assistant & Developer Guide"
Cohesion: 0.33
Nodes (5): 1. Codebase Knowledge Graph (`graphify-out/`), 3. Critical Project Invariants, 4. Verification Commands, AGENTS.md — AI Assistant & Developer Guide, serve_frontend()

## Knowledge Gaps
- **9 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `DualModelService` connect `DualModelService` to `character_builder.py`?**
  _High betweenness centrality (0.040) - this node is a cross-community bridge._
- **Should `App.jsx` be split into smaller, more focused modules?**
  _Cohesion score 0.0673076923076923 - nodes in this community are weakly interconnected._
- **Why does `build_character()` connect `character_builder.py` to `DualModelService`, `BaseModel`, `api.py`?**
  _High betweenness centrality (0.023) - this node is a cross-community bridge._
- **Should `SetupForm` be split into smaller, more focused modules?**
  _Cohesion score 0.12280701754385964 - nodes in this community are weakly interconnected._
- **Why does `KnowledgeService` connect `KnowledgeService` to `character_builder.py`, `os`?**
  _High betweenness centrality (0.022) - this node is a cross-community bridge._
- **Should `DualModelService` be split into smaller, more focused modules?**
  _Cohesion score 0.09759759759759759 - nodes in this community are weakly interconnected._
- **Should `⚔️ Pathfinder 2e Character Forge & AI Studio` be split into smaller, more focused modules?**
  _Cohesion score 0.05405405405405406 - nodes in this community are weakly interconnected._