# Graph Report - pathfinder_character_creator  (2026-12-23)

## Corpus Check
- 52 files · ~67,170 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 11 file(s) not represented in the graph (top: (none) 7, .bat 3, .iss 1)

## Summary
- 462 nodes · 808 edges · 23 communities (17 shown, 6 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 13 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `f7be3b32`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- App.jsx
- post
- SetupForm
- DualModelService
- ⚔️ Pathfinder 2e Character Forge & AI Studio
- character_builder.py
- package.json
- steps
- LauncherApp
- KnowledgeService
- Setup_Prerequisites.cs
- os
- load_custom_feats
- feat_excel_service.py
- api.py
- pathfinder-ai
- get
- pathbuilderAdapter.js
- AGENTS.md — AI Assistant & Developer Guide
- 🚀 How to Use
- clear_all_custom_feats
- React + Vite
- run_local.sh

## God Nodes (most connected - your core abstractions)
1. `SetupForm` - 37 edges
2. `build_character()` - 21 edges
3. `App()` - 19 edges
4. `react` - 19 edges
5. `DualModelService` - 18 edges
6. `lucide-react` - 16 edges
7. `LauncherApp` - 15 edges
8. `parse_user_intent()` - 14 edges
9. `load_custom_feats()` - 12 edges
10. `compile_aon()` - 11 edges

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

## Communities (23 total, 6 thin omitted)

### Community 0 - "App.jsx"
Cohesion: 0.08
Nodes (31): App(), getInitialTab(), initialCharacter, VALID_TABS, AIChatDrawer(), FormattedMessage(), generateClientCharacter(), renderInlineMarkdown() (+23 more)

### Community 1 - "post"
Cohesion: 0.13
Nodes (11): BuildCharacterRequest, generate_character_endpoint(), ingest_knowledge(), IngestRequest, load_model(), ModelLoadRequest, search_knowledge(), SearchRequest (+3 more)

### Community 3 - "DualModelService"
Cohesion: 0.10
Nodes (4): DualModelService, _worker(), _extract_item_names(), _rank_to_prof_bonus()

### Community 4 - "⚔️ Pathfinder 2e Character Forge & AI Studio"
Cohesion: 0.06
Nodes (35): 1. Application License, 1. 🛡️ Authentic Pathbuilder 2e Interface, 1. Standard Mode (Instant / Zero-Latency Engine), 2. Meta Llama 3.2 Attribution Notice, 2. Optional Local Neural LLM Mode (GGUF Models), 2. 🤖 Pathfinder AI Companion & Conversational Co-Pilot, 3. 📚 Knowledge Ingestion from Custom Text Files (LangChain RAG), 3. PathfinderAI Specialist Model License (+27 more)

### Community 5 - "character_builder.py"
Cohesion: 0.10
Nodes (17): 2. Architecture Map (Core Hubs), build_character(), calculate_ability_modifier(), calculate_continuous_attribute_scores(), get_armor_details(), get_class_proficiencies(), get_equipment_and_wealth(), get_level_scaled_skills_prof() (+9 more)

### Community 6 - "package.json"
Cohesion: 0.09
Nodes (25): dependencies, lucide-react@^1.48.0, react@^19.2.8, react-dom@^19.2.8, devDependencies, oxlint@^1.81.0, @types/react@^19.2.18, @types/react-dom@^19.2.7 (+17 more)

### Community 7 - "steps"
Cohesion: 0.08
Nodes (24): runs-on, steps, jobs, build-windows-release, name, on, push, workflow_dispatch (+16 more)

### Community 11 - "os"
Cohesion: 0.07
Nodes (12): _fallback_split_text(), main(), verify_security(), clean_aon_text(), compile_aon(), parse_action_cost(), compile_srd(), create_icon() (+4 more)

### Community 12 - "load_custom_feats"
Cohesion: 0.20
Nodes (6): delete_feat(), get_vault_feat_meta(), refresh_aon_feats(), delete_custom_feat(), load_custom_feats(), save_custom_feats()

### Community 13 - "feat_excel_service.py"
Cohesion: 0.20
Nodes (3): upload_feats_excel(), generate_feat_template_excel(), parse_feat_excel()

### Community 14 - "api.py"
Cohesion: 0.16
Nodes (4): advise_tactics(), chat_with_ai(), ChatRequest, TacticsRequest

### Community 15 - "pathfinder-ai"
Cohesion: 0.18
Nodes (10): context, dockerfile, build, container_name, environment, ports, restart, volumes (+2 more)

### Community 16 - "get"
Cohesion: 0.15
Nodes (7): download_feat_template(), get_model_status(), get_model_storage_config(), health_check(), list_custom_feats(), list_knowledge_documents(), missing_frontend_notice()

### Community 17 - "pathbuilderAdapter.js"
Cohesion: 0.31
Nodes (6): calcMod(), numToRankLetter(), numToRankName(), parsePathbuilderJson(), SRD_FEATS_LOOKUP, SRD_SPELLS_LOOKUP

### Community 18 - "AGENTS.md — AI Assistant & Developer Guide"
Cohesion: 0.33
Nodes (5): 1. Codebase Knowledge Graph (`graphify-out/`), 3. Critical Project Invariants, 4. Verification Commands, AGENTS.md — AI Assistant & Developer Guide, serve_frontend()

### Community 19 - "🚀 How to Use"
Cohesion: 0.33
Nodes (5): 1. First-Time Setup on Any Windows PC, 2. Daily Use, 🚀 How to Use, Pathfinder 2e Windows Native Installers & Launchers, 📦 What Was Created

### Community 21 - "React + Vite"
Cohesion: 0.50
Nodes (3): Expanding the Oxlint configuration, React Compiler, React + Vite

## Knowledge Gaps
- **6 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `DualModelService` connect `DualModelService` to `character_builder.py`?**
  _High betweenness centrality (0.044) - this node is a cross-community bridge._
- **Should `App.jsx` be split into smaller, more focused modules?**
  _Cohesion score 0.08116883116883117 - nodes in this community are weakly interconnected._
- **Why does `build_character()` connect `character_builder.py` to `post`, `DualModelService`, `load_custom_feats`, `api.py`?**
  _High betweenness centrality (0.026) - this node is a cross-community bridge._
- **Should `post` be split into smaller, more focused modules?**
  _Cohesion score 0.1286549707602339 - nodes in this community are weakly interconnected._
- **Why does `KnowledgeService` connect `KnowledgeService` to `character_builder.py`, `os`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._
- **Should `SetupForm` be split into smaller, more focused modules?**
  _Cohesion score 0.12280701754385964 - nodes in this community are weakly interconnected._
- **Should `DualModelService` be split into smaller, more focused modules?**
  _Cohesion score 0.09759759759759759 - nodes in this community are weakly interconnected._