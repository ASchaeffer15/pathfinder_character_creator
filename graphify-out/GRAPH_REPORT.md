# Graph Report - pathfinder_character_creator  (2026-12-23)

## Corpus Check
- 53 files · ~68,523 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 11 file(s) not represented in the graph (top: (none) 7, .bat 3, .iss 1)

## Summary
- 509 nodes · 913 edges · 17 communities (12 shown, 5 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 14 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `acc65ba3`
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
- sync_pfsrd2.py
- Setup_Prerequisites.cs
- os
- KnowledgeService
- pathfinder-ai
- api.py
- 🚀 How to Use
- React + Vite
- run_local.sh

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

## Communities (17 total, 5 thin omitted)

### Community 0 - "App.jsx"
Cohesion: 0.06
Nodes (41): dependencies, lucide-react@^1.48.0, react@^19.2.8, react-dom@^19.2.8, App(), getInitialTab(), initialCharacter, VALID_TABS (+33 more)

### Community 3 - "DualModelService"
Cohesion: 0.07
Nodes (6): _configure_hf_env(), DualModelService, _worker(), _extract_item_names(), _rank_to_prof_bonus(), _resolve_initial_storage_dir()

### Community 4 - "⚔️ Pathfinder 2e Character Forge & AI Studio"
Cohesion: 0.05
Nodes (36): 1. Application License, 1. 🛡️ Authentic Pathbuilder 2e Interface, 1. Standard Mode (Instant / Zero-Latency Engine), 2. Meta Llama 3.2 Attribution Notice, 2. Optional Local Neural LLM Mode (GGUF Models), 2. 🤖 Pathfinder AI Companion & Conversational Co-Pilot, 3. 📚 Knowledge Ingestion from Custom Text Files (LangChain RAG), 3. PathfinderAI Specialist Model License (+28 more)

### Community 5 - "character_builder.py"
Cohesion: 0.08
Nodes (25): 2. Architecture Map (Core Hubs), build_character(), get_vault_feat_meta(), calculate_ability_modifier(), calculate_continuous_attribute_scores(), get_armor_details(), get_class_proficiencies(), get_equipment_and_wealth() (+17 more)

### Community 6 - "package.json"
Cohesion: 0.11
Nodes (20): devDependencies, oxlint@^1.81.0, @types/react@^19.2.18, @types/react-dom@^19.2.7, vite@^8.3.0, @vitejs/plugin-react@^6.1.1, name, private (+12 more)

### Community 7 - "steps"
Cohesion: 0.06
Nodes (37): runs-on, steps, jobs, build-windows-release, publish-docker-image, name, on, push (+29 more)

### Community 9 - "sync_pfsrd2.py"
Cohesion: 0.28
Nodes (15): _append_prechunked_doc(), _build_condition_chunks(), _build_defense_gear_chunks(), _build_skill_chunks(), _build_specialization_chunks(), _build_trait_chunks(), _clean_text(), _extract_stat() (+7 more)

### Community 11 - "os"
Cohesion: 0.06
Nodes (14): delete_feat(), upload_feats_excel(), clear_all_custom_feats(), delete_custom_feat(), generate_feat_template_excel(), parse_feat_excel(), save_custom_feats(), _fallback_split_text() (+6 more)

### Community 15 - "pathfinder-ai"
Cohesion: 0.11
Nodes (18): INSTALL_AI, args, context, dockerfile, interval, retries, start_period, test (+10 more)

### Community 16 - "api.py"
Cohesion: 0.05
Nodes (29): 1. Codebase Knowledge Graph (`graphify-out/`), 3. Critical Project Invariants, 4. Verification Commands, AGENTS.md — AI Assistant & Developer Guide, add_security_headers(), advise_tactics(), BuildCharacterRequest, chat_with_ai() (+21 more)

### Community 19 - "🚀 How to Use"
Cohesion: 0.33
Nodes (5): 1. First-Time Setup on Any Windows PC, 2. Daily Use, 🚀 How to Use, Pathfinder 2e Windows Native Installers & Launchers, 📦 What Was Created

### Community 21 - "React + Vite"
Cohesion: 0.50
Nodes (3): Expanding the Oxlint configuration, React Compiler, React + Vite

## Knowledge Gaps
- **5 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `DualModelService` connect `DualModelService` to `character_builder.py`?**
  _High betweenness centrality (0.039) - this node is a cross-community bridge._
- **Should `App.jsx` be split into smaller, more focused modules?**
  _Cohesion score 0.06180733162830349 - nodes in this community are weakly interconnected._
- **Why does `build_character()` connect `character_builder.py` to `DualModelService`, `api.py`?**
  _High betweenness centrality (0.023) - this node is a cross-community bridge._
- **Should `SetupForm` be split into smaller, more focused modules?**
  _Cohesion score 0.11794871794871795 - nodes in this community are weakly interconnected._
- **Why does `KnowledgeService` connect `KnowledgeService` to `character_builder.py`, `os`?**
  _High betweenness centrality (0.022) - this node is a cross-community bridge._
- **Should `DualModelService` be split into smaller, more focused modules?**
  _Cohesion score 0.07092198581560284 - nodes in this community are weakly interconnected._
- **Should `⚔️ Pathfinder 2e Character Forge & AI Studio` be split into smaller, more focused modules?**
  _Cohesion score 0.05405405405405406 - nodes in this community are weakly interconnected._