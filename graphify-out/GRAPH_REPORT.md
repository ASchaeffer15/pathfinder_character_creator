# Graph Report - pathfinder_character_creator  (2026-12-23)

## Corpus Check
- 53 files · ~70,245 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 11 file(s) not represented in the graph (top: (none) 7, .bat 3, .iss 1)

## Summary
- 530 nodes · 949 edges · 22 communities (15 shown, 7 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 14 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `7e8e2cf5`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- App.jsx
- SetupForm
- DualModelService
- ⚔️ Pathfinder 2e Character Forge & AI Studio
- character_builder.py
- package.json
- steps
- LauncherApp
- Setup_Prerequisites.cs
- sync_pfsrd2.py
- api.py
- KnowledgeService
- post
- pathfinder-ai
- get
- feat_excel_service.py
- 🚀 How to Use
- set_model_storage_config
- React + Vite
- run_local.sh
- clear_all_custom_feats
- delete_feat

## God Nodes (most connected - your core abstractions)
1. `SetupForm` - 37 edges
2. `DualModelService` - 23 edges
3. `build_character()` - 21 edges
4. `App()` - 19 edges
5. `react` - 19 edges
6. `sync_pfsrd2()` - 17 edges
7. `lucide-react` - 16 edges
8. `with` - 16 edges
9. `LauncherApp` - 15 edges
10. `parse_user_intent()` - 14 edges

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

## Communities (22 total, 7 thin omitted)

### Community 0 - "App.jsx"
Cohesion: 0.07
Nodes (36): App(), getInitialTab(), initialCharacter, VALID_TABS, AIChatDrawer(), FormattedMessage(), renderInlineMarkdown(), AIStudioTab() (+28 more)

### Community 3 - "DualModelService"
Cohesion: 0.08
Nodes (4): DualModelService, _worker(), _extract_item_names(), _rank_to_prof_bonus()

### Community 4 - "⚔️ Pathfinder 2e Character Forge & AI Studio"
Cohesion: 0.05
Nodes (41): 1. Application License, 1. 🛡️ Authentic Pathbuilder 2e Interface, 1. Standard Mode (Instant / Zero-Latency Engine), 2. Meta Llama 3.2 Attribution Notice, 2. Optional Local Neural LLM Mode (GGUF Models), 2. 🤖 Pathfinder AI Companion & Conversational Co-Pilot, 3. 📚 Knowledge Ingestion from Custom Text Files (LangChain RAG), 3. PathfinderAI Specialist Model License (+33 more)

### Community 5 - "character_builder.py"
Cohesion: 0.15
Nodes (18): 1. Codebase Knowledge Graph (`graphify-out/`), 2. Architecture Map (Core Hubs), 4. Verification Commands, AGENTS.md — AI Assistant & Developer Guide, build_character(), calculate_ability_modifier(), calculate_continuous_attribute_scores(), get_armor_details() (+10 more)

### Community 6 - "package.json"
Cohesion: 0.09
Nodes (25): dependencies, lucide-react@^1.48.0, react@^19.2.8, react-dom@^19.2.8, devDependencies, oxlint@^1.81.0, @types/react@^19.2.18, @types/react-dom@^19.2.7 (+17 more)

### Community 7 - "steps"
Cohesion: 0.06
Nodes (37): runs-on, steps, jobs, build-windows-release, publish-docker-image, name, on, push (+29 more)

### Community 11 - "sync_pfsrd2.py"
Cohesion: 0.05
Nodes (31): _fallback_split_text(), _configure_hf_env(), _resolve_initial_storage_dir(), main(), verify_security(), clean_aon_text(), compile_aon(), parse_action_cost() (+23 more)

### Community 12 - "api.py"
Cohesion: 0.16
Nodes (4): advise_tactics(), HFTokenRequest, save_hf_token(), TacticsRequest

### Community 14 - "post"
Cohesion: 0.13
Nodes (11): BuildCharacterRequest, chat_with_ai(), ChatRequest, generate_character_endpoint(), ingest_knowledge(), IngestRequest, load_model(), ModelLoadRequest (+3 more)

### Community 15 - "pathfinder-ai"
Cohesion: 0.11
Nodes (18): INSTALL_AI, args, context, dockerfile, interval, retries, start_period, test (+10 more)

### Community 16 - "get"
Cohesion: 0.12
Nodes (10): 3. Critical Project Invariants, download_feat_template(), get_hf_token_status(), get_model_status(), get_model_storage_config(), health_check(), list_custom_feats(), list_knowledge_documents() (+2 more)

### Community 17 - "feat_excel_service.py"
Cohesion: 0.13
Nodes (8): upload_feats_excel(), get_vault_feat_meta(), refresh_aon_feats(), delete_custom_feat(), generate_feat_template_excel(), load_custom_feats(), parse_feat_excel(), save_custom_feats()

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
- **7 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `DualModelService` connect `DualModelService` to `character_builder.py`, `sync_pfsrd2.py`?**
  _High betweenness centrality (0.052) - this node is a cross-community bridge._
- **Should `App.jsx` be split into smaller, more focused modules?**
  _Cohesion score 0.06845238095238096 - nodes in this community are weakly interconnected._
- **Why does `build_character()` connect `character_builder.py` to `DualModelService`, `sync_pfsrd2.py`, `api.py`, `post`, `feat_excel_service.py`?**
  _High betweenness centrality (0.024) - this node is a cross-community bridge._
- **Should `SetupForm` be split into smaller, more focused modules?**
  _Cohesion score 0.12280701754385964 - nodes in this community are weakly interconnected._
- **Why does `KnowledgeService` connect `KnowledgeService` to `character_builder.py`, `sync_pfsrd2.py`?**
  _High betweenness centrality (0.022) - this node is a cross-community bridge._
- **Should `DualModelService` be split into smaller, more focused modules?**
  _Cohesion score 0.08115942028985507 - nodes in this community are weakly interconnected._
- **Should `⚔️ Pathfinder 2e Character Forge & AI Studio` be split into smaller, more focused modules?**
  _Cohesion score 0.047619047619047616 - nodes in this community are weakly interconnected._