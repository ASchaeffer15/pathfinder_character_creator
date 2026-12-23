# Graph Report - pathfinder_character_creator  (2026-12-23)

## Corpus Check
- 53 files · ~69,204 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 11 file(s) not represented in the graph (top: (none) 7, .bat 3, .iss 1)

## Summary
- 485 nodes · 885 edges · 22 communities (17 shown, 5 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 14 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `07f92bcb`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- App.jsx
- feat_excel_service.py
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
- test_feats_api.py
- api.py
- pathfinder-ai
- get
- AGENTS.md — AI Assistant & Developer Guide
- 🚀 How to Use
- clear_all_custom_feats
- React + Vite
- run_local.sh
- set_model_storage_config

## God Nodes (most connected - your core abstractions)
1. `SetupForm` - 37 edges
2. `build_character()` - 21 edges
3. `App()` - 19 edges
4. `react` - 19 edges
5. `DualModelService` - 18 edges
6. `sync_pfsrd2()` - 17 edges
7. `lucide-react` - 16 edges
8. `LauncherApp` - 15 edges
9. `parse_user_intent()` - 14 edges
10. `load_custom_feats()` - 14 edges

## Surprising Connections (you probably didn't know these)
- `2. Architecture Map (Core Hubs)` --references--> `KnowledgeService`  [INFERRED]
  AGENTS.md → backend/knowledge_service.py
- `2. Architecture Map (Core Hubs)` --references--> `DualModelService`  [INFERRED]
  AGENTS.md → backend/model_service.py
- `2. Architecture Map (Core Hubs)` --references--> `build_character()`  [INFERRED]
  AGENTS.md → backend/character_builder.py
- `2. Architecture Map (Core Hubs)` --references--> `parse_user_intent()`  [INFERRED]
  AGENTS.md → backend/character_builder.py
- `3. Critical Project Invariants` --references--> `serve_frontend()`  [INFERRED]
  AGENTS.md → backend/api.py

## Import Cycles
- None detected.

## Communities (22 total, 5 thin omitted)

### Community 0 - "App.jsx"
Cohesion: 0.07
Nodes (37): App(), getInitialTab(), initialCharacter, VALID_TABS, AIChatDrawer(), FormattedMessage(), generateClientCharacter(), renderInlineMarkdown() (+29 more)

### Community 1 - "feat_excel_service.py"
Cohesion: 0.12
Nodes (8): delete_feat(), upload_feats_excel(), get_vault_feat_meta(), refresh_aon_feats(), delete_custom_feat(), load_custom_feats(), parse_feat_excel(), save_custom_feats()

### Community 3 - "DualModelService"
Cohesion: 0.10
Nodes (4): DualModelService, _worker(), _extract_item_names(), _rank_to_prof_bonus()

### Community 4 - "⚔️ Pathfinder 2e Character Forge & AI Studio"
Cohesion: 0.05
Nodes (36): 1. Application License, 1. 🛡️ Authentic Pathbuilder 2e Interface, 1. Standard Mode (Instant / Zero-Latency Engine), 2. Meta Llama 3.2 Attribution Notice, 2. Optional Local Neural LLM Mode (GGUF Models), 2. 🤖 Pathfinder AI Companion & Conversational Co-Pilot, 3. 📚 Knowledge Ingestion from Custom Text Files (LangChain RAG), 3. PathfinderAI Specialist Model License (+28 more)

### Community 5 - "character_builder.py"
Cohesion: 0.11
Nodes (17): 2. Architecture Map (Core Hubs), build_character(), calculate_ability_modifier(), calculate_continuous_attribute_scores(), get_armor_details(), get_class_proficiencies(), get_equipment_and_wealth(), get_level_scaled_skills_prof() (+9 more)

### Community 6 - "package.json"
Cohesion: 0.09
Nodes (25): dependencies, lucide-react@^1.48.0, react@^19.2.8, react-dom@^19.2.8, devDependencies, oxlint@^1.81.0, @types/react@^19.2.18, @types/react-dom@^19.2.7 (+17 more)

### Community 7 - "steps"
Cohesion: 0.08
Nodes (24): runs-on, steps, jobs, build-windows-release, name, on, push, workflow_dispatch (+16 more)

### Community 9 - "sync_pfsrd2.py"
Cohesion: 0.14
Nodes (19): clean_aon_text(), compile_aon(), parse_action_cost(), compile_srd(), _append_prechunked_doc(), _build_condition_chunks(), _build_defense_gear_chunks(), _build_skill_chunks() (+11 more)

### Community 11 - "os"
Cohesion: 0.08
Nodes (8): _fallback_split_text(), KnowledgeService, main(), verify_security(), create_icon(), fine_tune_lora(), ingest_text_file(), main()

### Community 12 - "test_feats_api.py"
Cohesion: 0.25
Nodes (3): download_feat_template(), generate_feat_template_excel(), run_tests()

### Community 14 - "api.py"
Cohesion: 0.11
Nodes (13): advise_tactics(), BuildCharacterRequest, chat_with_ai(), ChatRequest, generate_character_endpoint(), ingest_knowledge(), IngestRequest, load_model() (+5 more)

### Community 15 - "pathfinder-ai"
Cohesion: 0.18
Nodes (10): context, dockerfile, build, container_name, environment, ports, restart, volumes (+2 more)

### Community 16 - "get"
Cohesion: 0.18
Nodes (6): get_model_status(), get_model_storage_config(), health_check(), list_custom_feats(), list_knowledge_documents(), missing_frontend_notice()

### Community 18 - "AGENTS.md — AI Assistant & Developer Guide"
Cohesion: 0.33
Nodes (5): 1. Codebase Knowledge Graph (`graphify-out/`), 3. Critical Project Invariants, 4. Verification Commands, AGENTS.md — AI Assistant & Developer Guide, serve_frontend()

### Community 19 - "🚀 How to Use"
Cohesion: 0.33
Nodes (5): 1. First-Time Setup on Any Windows PC, 2. Daily Use, 🚀 How to Use, Pathfinder 2e Windows Native Installers & Launchers, 📦 What Was Created

### Community 21 - "React + Vite"
Cohesion: 0.50
Nodes (3): Expanding the Oxlint configuration, React Compiler, React + Vite

### Community 23 - "set_model_storage_config"
Cohesion: 0.33
Nodes (3): add_security_headers(), set_model_storage_config(), StorageConfigRequest

## Knowledge Gaps
- **5 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `DualModelService` connect `DualModelService` to `character_builder.py`?**
  _High betweenness centrality (0.045) - this node is a cross-community bridge._
- **Should `App.jsx` be split into smaller, more focused modules?**
  _Cohesion score 0.0673076923076923 - nodes in this community are weakly interconnected._
- **Why does `build_character()` connect `character_builder.py` to `feat_excel_service.py`, `DualModelService`, `api.py`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._
- **Should `feat_excel_service.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12121212121212122 - nodes in this community are weakly interconnected._
- **Why does `KnowledgeService` connect `os` to `character_builder.py`?**
  _High betweenness centrality (0.024) - this node is a cross-community bridge._
- **Should `SetupForm` be split into smaller, more focused modules?**
  _Cohesion score 0.12280701754385964 - nodes in this community are weakly interconnected._
- **Should `DualModelService` be split into smaller, more focused modules?**
  _Cohesion score 0.09759759759759759 - nodes in this community are weakly interconnected._