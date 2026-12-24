# ⚔️ Pathfinder 2e Character Forge & AI Studio

<div align="center">

[![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-blue.svg?logo=python&logoColor=white)](https://python.org)
[![React](https://img.shields.io/badge/Frontend-React%20%7C%20Vite-61dafb.svg?logo=react&logoColor=black)](https://reactjs.org/)
[![Docker](https://img.shields.io/badge/Deployment-Docker%20%7C%20Compose-2496ed.svg?logo=docker&logoColor=white)](https://docker.com)
[![Security](https://img.shields.io/badge/Security-pip--audit%20Verified%20(0%20CVEs)-success.svg?logo=shield&logoColor=white)](https://pypi.org/project/pip-audit/)
[![HuggingFace](https://img.shields.io/badge/Optional%20AI-GGUF%20Local%20Models-ffd21e.svg?logo=huggingface&logoColor=black)](https://huggingface.co/mradermacher/PathfinderAI-GGUF)
[![License](https://img.shields.io/badge/License-Apache%202.0-orange.svg)](LICENSE)

**A free, private Pathfinder 2nd Edition (Remaster) Character Builder, Tabletop Sheet, and AI Co-Pilot that runs right on your own computer.**

No subscriptions. No paid API keys. No gaming PC required.

</div>

---

## 🧭 What Is This?

**Pathfinder 2e Character Forge & AI Studio** is a desktop web app for Pathfinder 2nd Edition (Remaster) players and Game Masters. It combines:

- **A complete Level 1–20 Character Builder & Live Sheet** inspired by Pathbuilder 2e (over 8,800 feats, 29 classes, 52 ancestries, 438 heritages, 521 backgrounds, 2,700+ spells, weapons, armor, and runes).
- **A built-in Dice Roller & Tactical Combat Helper** (automatic Multiple Attack Penalty rolls, Raise Shield / Shield Block tracking, and combat turn suggestions).
- **A Friendly AI Co-Pilot** that brainstorms character ideas, answers rules questions, reviews whatever character is currently on your screen, and adds recommended feats/spells with one click.
- **Easy Homebrew Support** — upload your own custom feats from an Excel/Google Sheets template, or feed in your campaign lore and house rules from plain `.txt` / `.md` files.

> [!TIP]
> **Works immediately on any normal laptop or desktop.** Out of the box, the app runs in **Standard Mode** (instant, lightweight, zero GPU needed, no accounts required). Optional large local AI models are available later only if you want them.

---

## 📑 Quick Navigation

| For Players & Game Masters | For Power Users & Developers |
|---|---|
| 1. [Quick Start (Pick Your Setup)](#-quick-start--pick-the-easiest-way-to-run-it) | 6. [Optional: Local AI Models & Hugging Face](#-optional-local-ai-models--hugging-face-setup) |
| 2. [How to Use the App (Feature Tour)](#-how-to-use-the-app-feature-tour) | 7. [Refreshing Official Remaster Rules](#-refreshing-official-pf2e-rules-data) |
| 3. [Adding Homebrew Feats & Campaign Lore](#-adding-your-own-homebrew-feats--campaign-lore) | 8. [Architecture, Dev Mode, Tests & API](#-developer--technical-reference) |
| 4. [Standard Mode vs. Optional Local AI](#-standard-mode-vs-optional-local-ai-mode) | 9. [Licenses, Models & Paizo Legal Notices](#-licensing-model-references--legal-notices) |
| 5. [Frequently Asked Questions & Troubleshooting](#-faq--troubleshooting) | 10. [Contributing](#-contributing) |

---

## 🚀 Quick Start — Pick the Easiest Way to Run It

Choose whichever option feels most comfortable:

| Option | Best For | What You Need Installed | Setup Time |
|---|---|---|---|
| **Option 1: Windows 1-Click** | Most Windows users (no terminal needed) | [Python 3.10+](https://www.python.org/downloads/) | ~2 minutes |
| **Option 2: Mac / Linux Script** | macOS and Linux users | Python 3.10+ | ~2 minutes |
| **Option 3: Docker** | Users who already have Docker Desktop | [Docker Desktop](https://www.docker.com/products/docker-desktop/) | ~1 minute |
| **Option 4: Free Cloud Hosting (Render)** | Share online with your tabletop group (no install!) | Free [Render.com](https://render.com) account | ~3 minutes |

---

### Option 1: Windows (Easiest — No Coding Required)

1. **Install Python (one time only):**
   - Download Python 3.11 or 3.12 from **[python.org/downloads](https://www.python.org/downloads/)**.
   - During setup, **check the box that says `Add python.exe to PATH`**, then click **Install Now**.
2. **Download this app:**
   - Click the green **`<> Code`** button at the top of this GitHub page → click **Download ZIP**.
   - Right-click the downloaded `.zip` file → **Extract All…** into a folder (for example `Documents\pathfinder_character_creator`).
   *(If you use Git, you can instead run `git clone https://github.com/ASchaeffer15/pathfinder_character_creator.git`.)*
3. **Start the app:**
   - Open the extracted folder and **double-click `run_local.bat`**.
   - On the very first run, it automatically installs the lightweight requirements (~1 minute).
   - Your web browser will open automatically to **[http://localhost:8000](http://localhost:8000)**.

> [!NOTE]
> Keep the black terminal window open while using the app. To close the app when you're finished playing, simply close that window. Next time, double-clicking `run_local.bat` starts in just a few seconds!

---

### Option 2: macOS / Linux

1. **Download this app:**
   - Download and unzip via the green **`<> Code` → Download ZIP** button on GitHub, **or** run:
     ```bash
     git clone https://github.com/ASchaeffer15/pathfinder_character_creator.git
     cd pathfinder_character_creator
     ```
2. **Start the app:**
   ```bash
   chmod +x run_local.sh
   ./run_local.sh
   ```
3. Your browser opens automatically to **[http://localhost:8000](http://localhost:8000)** (or open it manually if your browser doesn't launch).

---

### Option 3: Docker (Zero Python Setup)

If you already use **Docker Desktop**:

1. Download or clone this repository into a folder.
2. **Start it with 1 click:**
   - **Windows:** Double-click **`run_docker.bat`**.
   - **macOS / Linux:** Run `chmod +x run_docker.sh && ./run_docker.sh`.
   - *(Or run `docker compose up --build` in any terminal.)*
3. Open **[http://localhost:8000](http://localhost:8000)** in your browser.

#### ⚙️ Customizing Docker Settings with `.env` (No Code Required)

The repository includes a ready-to-use **[`.env.example`](.env.example)** template. The first time you run `run_docker.bat` or `./run_docker.sh`, it automatically creates a personal **`.env`** file for you (or you can copy `.env.example` and rename it to `.env` yourself).

Open `.env` in Notepad / TextEdit, change any value, save, and restart `run_docker.bat` (or `./run_docker.sh`):

| Property | Options / Example | What It Does |
|---|---|---|
| **`AI_MODE`** | `standard` *(default)*, `cpu`, or `gpu` | **`standard`** = fast ~300 MB build, works on any PC/Mac.<br>**`cpu`** = installs optional PyTorch/Transformers local AI on CPU.<br>**`gpu`** = installs local AI **and** attaches your NVIDIA GPU automatically! |
| **`PORT`** | `8000` *(default)* or `8080` | Changes the browser address (e.g., `http://localhost:8080`) if port `8000` is busy. |
| **`HF_TOKEN`** | `hf_...` *(leave blank if not needed)* | Optional free Hugging Face Read token for faster downloads or gated models. *(You can also paste this in the Web UI under **AI Studio & Knowledge**.)* |
| **`INSTALL_AI`** | `false` *(default)* or `true` | Only needed if you run `docker compose up --build` directly instead of `run_docker.bat` / `run_docker.sh`. |
| **`COMPOSE_FILE`** | *(commented out by default)* | Uncomment `COMPOSE_PATH_SEPARATOR=:` and `COMPOSE_FILE=docker-compose.yml:docker-compose.gpu.yml` in `.env` if you run plain `docker compose up --build` and want NVIDIA GPU passthrough automatically with no `-f` flags. |
| **`ALLOW_REMOTE_STORAGE_CONFIG`** | `false` *(default)* | Security setting — keeps model storage path changes restricted to your local computer (`localhost`). |

> [!NOTE]
> **Why `.env.example` instead of committing `.env`?** `.env` is intentionally ignored by Git (`.gitignore`) so your personal settings and `HF_TOKEN` can **never** be accidentally uploaded to GitHub.

<details>
<summary><b>Extra Docker CLI commands (prebuilt GHCR image or manual GPU flag)</b></summary>

- **Enable NVIDIA GPU passthrough from the command line without editing `.env`:**
  ```bash
  INSTALL_AI=true docker compose -f docker-compose.yml -f docker-compose.gpu.yml up --build
  ```
  *(Once running, use the **CPU Mode / GPU Mode** toggle button in **AI Studio & Knowledge** to switch anytime.)*
- **Run from a published GitHub Container Registry image (zero clone):**
  ```bash
  docker run -p 8000:8000 ghcr.io/aschaeffer15/pathfinder_character_creator:latest
  ```

</details>

---

### Option 4: Deploy Free Online on Render.com (PostgreSQL + User Accounts)

Want to host the app online for your whole tabletop group for **$0/month**? This repository includes a 1-click **[`render.yaml`](render.yaml)** Blueprint for [Render's Free Tier](https://render.com/docs/free):

1. Push/fork this repository on GitHub.
2. Sign in to **[dashboard.render.com](https://dashboard.render.com)** → click **New +** → **Blueprint**.
3. Select this repository and click **Apply** — Render automatically creates:
   - A **Free Python Web Service** running Standard Mode (512 MB RAM — no GPU/PyTorch needed, prebuilt React UI included).
   - A **Free PostgreSQL Database** automatically wired to `DATABASE_URL`.
4. Open your live `https://<your-app>.onrender.com` URL and click **`Cloud Vault`** in the top bar!
   - Players can **Create a Free Account** (email + password hashed with `scrypt`, stored in PostgreSQL with secure `HttpOnly` session cookies).
   - Each player can save, load, update, and delete **up to 3 Pathfinder 2e characters** in PostgreSQL (enforced server-side).

> [!IMPORTANT]
> **Render Free Tier Limits to Know:**
> - **15-minute idle sleep:** Free web services spin down after 15 minutes without visitors (~50s cold start on the next visit).
> - **30-day Free Postgres expiration:** Render Free PostgreSQL databases expire after 30 days. To keep characters forever for free, create a free Postgres database on [Neon](https://neon.tech) or [Supabase](https://supabase.com) and paste its connection string into Render's `DATABASE_URL` environment variable — zero code changes required!
> - **Standard Mode only on Render Free:** 512 MB RAM cannot load multi-GB local GPU models, so Render runs the instant Zero-Latency PF2e Rules Engine + Local RAG + Character Forge + Cloud Vault.
> - **Want Free Generative AI Chat on Render?** In your Render service → **Environment**, set three optional variables to connect any free OpenAI-compatible LLM (still **$0/month**, zero extra RAM!):
>   - **Groq (Free Llama 3.3 70B):** `LLM_API_BASE_URL=https://api.groq.com/openai/v1`, `LLM_API_MODEL=llama-3.3-70b-versatile`, `LLM_API_KEY=<your-free-key>`
>   - **Google Gemini (Free):** `LLM_API_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai`, `LLM_API_MODEL=gemini-2.0-flash`, `LLM_API_KEY=<your-free-key>`
>   - **Your own PC running `PathfinderAI-GGUF` (Ollama / LM Studio + Cloudflare Tunnel):** `LLM_API_BASE_URL=https://<your-tunnel>/v1`, `LLM_API_MODEL=pathfinder-ai` (auto-falls back to the built-in Rules Engine whenever your PC is off!).

---

## 🎮 How to Use the App (Feature Tour)

Once **[http://localhost:8000](http://localhost:8000)** is open in your browser, here is what each tab does:

| Tab / Panel | What You Can Do |
|---|---|
| **Top Status Ribbon** | See your live **AC**, **Hit Points** (with quick `+1 / +5 / -1 / -5` buttons and **8-Hour Rest**), **Perception**, **Fortitude / Reflex / Will Saves**, **Speed**, and **Hero Points**. |
| **`[Sheet]` Tabletop Sheet** | View your 6 Ability Scores, roll **Strikes** with automatic **Multiple Attack Penalty (MAP)** (`1st`, `2nd -5/-4`, `3rd -10/-8`), toggle **Raise Shield (+2 AC)** / **Shield Block**, and click any of the **16 Skills** (with **U / T / E / M / L** proficiency ranks) to roll immediately. |
| **`[Build]` Level 1–20 Builder** | Create or level up a hero step-by-step: Ancestry & Heritage → Background → Class & Key Ability → 4 Free Ability Boosts → Level 1–20 feats and milestones. |
| **`[Feats]` Codex & Homebrew** | Search and filter 8,800+ official Remaster feats (Ancestry, Class, General, Skill), add them with 1 click, or import your own custom feats from Excel/Google Sheets. |
| **`[Spells]` Grimoire** | Track Spell Attack, Spell DC, Cantrips, Spell Slots (Ranks 1–10), and Focus Spells. |
| **`[Gear]` Inventory & Bulk** | Manage weapons, armor, runes, gear, coins (CP / SP / GP / PP), and live Bulk / Encumbrance warnings. |
| **`[Lore & Bio]`** | Keep your backstory, patron deity, edicts, anathema, and session notes in one place. |
| **`[Tactical Advisor]`** | Describe what's happening in combat (e.g., *"solo boss ogre ahead"*) to get PF2e 3-action turn suggestions using your character's real modifiers and clickable roll buttons. |
| **`[AI Companion]` Chat Drawer** | Chat about rules, brainstorm builds from scratch or from a character concept, or ask for feedback on the exact character currently displayed on screen. You can also roll dice directly in chat by typing `/roll 1d20+7`. |
| **🎲 Dice Tray & 💾 Save/Load** | Roll any polyhedral die (`d4`–`d100`) with Natural 20 / Natural 1 highlights. Export your character to a `.json` file (compatible with **Pathbuilder 2e** JSON) and re-import it anytime. |

---

## 📝 Adding Your Own Homebrew Feats & Campaign Lore

You don't need to know any programming to add your table's custom rules!

### 1. Custom Homebrew Feats (Using Excel or Google Sheets)
1. Open the **`[Feats]`** tab in the app and click **Download Excel Template**.
2. Open the downloaded `.xlsx` file in Microsoft Excel, LibreOffice Calc, or Google Sheets.
3. Add your homebrew feats (Name, Type, Level, Actions, Prerequisites, Traits, Description) and save.
4. Drag and drop your spreadsheet back into the **`[Feats]`** tab.
5. Your custom feats are immediately searchable, clickable to add to characters, and known by the AI Companion!

### 2. Custom Campaign Lore & House Rules (Plain Text Files)
1. Save your setting notes, house rules, or custom archetypes as a `.txt` or `.md` file.
2. Open the **`[AI Studio & Knowledge]`** tab.
3. Under **Add Training Knowledge from Text File**, upload your file (or paste text directly) and click **Train / Ingest**.
4. Make sure the **Knowledge / RAG** toggle is enabled in chat — the AI Companion will now pull from your campaign notes when answering questions!

---

## 💻 Standard Mode vs. Optional Local AI Mode

The app is designed so **everyone can run it smoothly**, regardless of computer hardware:

### ✅ Standard Mode (Default — Recommended for Most Users)
- Runs **instantly** on any everyday Windows, Mac, or Linux computer.
- Includes the complete Level 1–20 Character Builder, 8,800+ feats, spells, equipment runes, tactical combat advisor, custom Excel feats, campaign text memory, and built-in PF2e Rules & Chat Engine.
- **No graphics card (GPU) required**, **no Hugging Face account required**, and uses only **~1.5 GB** of disk space and **4 GB RAM**.

### 🧠 Optional Local Neural LLM Mode (For Power Users with High-End Hardware)
- Only needed if you want to download multi-gigabyte open-weights AI models (`Llama 3.2 3B` or `PathfinderAI 32B`) to run full generative neural text locally on your own machine.

| Mode / Tier | Graphics Card (VRAM) | System RAM | Disk Space | Account Needed? |
|---|---|---|---|---|
| **Standard Mode (Default)** | None needed (CPU) | 4 GB+ (8 GB rec.) | ~1.5 GB | None |
| **Local AI — Llama 3.2 3B** *(Conversational)* | 4 GB+ VRAM *(optional)* | 8 GB+ | ~2.2 GB | Optional (free HF) |
| **Local AI — PathfinderAI 32B** *(Deep Rules)* | 16–24 GB VRAM *(optional)* | 32 GB+ | ~18.5 GB | Optional (free HF) |

---

## 🤗 Optional: Local AI Models & Hugging Face Setup

> [!NOTE]
> **Skip this entire section if you are happy with Standard Mode!** You only need this if you want to download local GGUF neural models with higher download speeds or access gated Hugging Face model repositories.

### Step 1: Install Optional AI Packages
- **Native Python install:**
  ```bash
  pip install -r requirements-ai.txt
  # Recommended for fast quantized GGUF inference on consumer GPUs/CPUs:
  pip install llama-cpp-python
  ```
- **Docker install:**
  ```bash
  INSTALL_AI=true docker compose up --build
  ```

### Step 2: Create a Free Hugging Face Account & Read Token
1. Go to **[huggingface.co/join](https://huggingface.co/join)**, sign up with your email, and verify your account via the confirmation email.
2. Open **[huggingface.co/settings/tokens](https://huggingface.co/settings/tokens)** (or click your profile icon → **Settings** → **Access Tokens**).
3. Click **+ Create new token**, choose **Read** (write access is not needed), name it `pathfinder-character-forge`, and click **Create token**.
4. Copy the token (it starts with `hf_...`).

> [!CAUTION]
> Treat your `hf_...` token like a password — never share it publicly or commit it to Git.

### Step 3: Connect Your Token in the App (Works in Docker, Windows, Mac & Linux)
Choose **any one** of these three methods:

1. **In the Web UI (Easiest — works everywhere, including Docker):**
   - Open **[http://localhost:8000](http://localhost:8000)** → **`[AI Studio & Knowledge]`** tab.
   - Under **Hugging Face Access Token (Optional)**, paste your `hf_...` token and click **Save & Verify Token**.
   - Your token is saved privately on your machine in `data/hf_token.json` (mounted at `/app/data` in Docker so it persists across restarts, gitignored, and never sent back to the browser).
2. **Docker `.env` or `docker run -e`:**
   - Create a `.env` file next to `docker-compose.yml` containing `HF_TOKEN=hf_your_token_here`, then run `INSTALL_AI=true docker compose up --build`.
   - Or pass it directly: `docker run -p 8000:8000 -e HF_TOKEN=hf_your_token_here ...`
3. **Terminal / CLI (Native Python):**
   - Run `hf auth login`, or set an environment variable before starting:
     - **Windows PowerShell:** `$env:HF_TOKEN = "hf_your_token_here"; python run_app.py`
     - **macOS / Linux:** `export HF_TOKEN="hf_your_token_here" && python run_app.py`

### Step 4: Choose Where Large Models Are Stored
By default, downloaded models and Hugging Face caches are saved inside this project's `models/` folder (so they won't silently fill up your `C:\Users\...` folder on Windows). To store models on another drive (e.g., `D:\AI_Models`), update the **Model Storage & Cache Directory** box inside the **`[AI Studio & Knowledge]`** tab.

*(If you ever load a gated repo such as `meta-llama/Llama-3.2-3B-Instruct`, visit its page on Hugging Face while signed in and click **Agree and access repository** first. The default GGUF repos work immediately without approval.)*

---

## ❓ FAQ & Troubleshooting

<details>
<summary><b>Do I need an internet connection, OpenAI key, or paid subscription?</b></summary>

No. Once installed, everything runs 100% locally on your computer with no accounts, subscriptions, or paid API keys. Internet is only needed when you initially download the app (or if you choose to refresh rules / download optional Hugging Face models).

</details>

<details>
<summary><b>"Python was not found" when double-clicking <code>run_local.bat</code> on Windows</b></summary>

Re-run the Python installer from [python.org/downloads](https://www.python.org/downloads/), choose **Modify**, and make sure **Add Python to environment variables / PATH** is checked. Then double-click `run_local.bat` again.

</details>

<details>
<summary><b>"Address already in use" / Port 8000 is busy</b></summary>

Another app is already using port `8000`. Start the app on a different port (like `8080`):
- **Windows PowerShell:** `$env:PORT = "8080"; python run_app.py`
- **macOS / Linux:** `PORT=8080 ./run_local.sh`
- **Docker:** `PORT=8080 docker compose up --build`

Then open `http://localhost:8080`.

</details>

<details>
<summary><b>Where are my characters, custom feats, and campaign notes saved?</b></summary>

- **Characters:** Use the **Export JSON** button in the top bar to save character files anywhere on your computer (and **Import JSON** to load them back — Pathbuilder 2e JSON is supported).
- **Custom Feats & Campaign Notes:** Stored locally inside the project's `data/` folder (`data/custom_feats.json` and `data/knowledge_vectors.json`).

</details>

<details>
<summary><b>How do I run manually without the 1-click script?</b></summary>

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
python run_app.py
```
**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python run_app.py
```
Then open **[http://localhost:8000](http://localhost:8000)**.

</details>

---

## 🔄 Refreshing Official PF2e Rules Data

The app already ships with pre-compiled PF2e Remaster datasets and rules memory, so you don't need to run these unless new Paizo books come out:

- **Refresh Remaster Rules Memory (~5 seconds, zero Git required):**
  Pulls updated conditions, skills, actions, weapon/armor specializations, shields, armor, and traits (*Player Core*, *Player Core 2*, *GM Core*, *Treasure Vault Remastered*, *War of Immortals*, *Howl of the Wild*, *Battlecry!*) from [`devonjones/PFSRD2-Data`](https://github.com/devonjones/PFSRD2-Data):
  ```bash
  python -m scripts.sync_pfsrd2 --reset-memory
  ```
- **Re-scrape & Recompile Archives of Nethys Builder Data:**
  Queries the official Archives of Nethys Elasticsearch cluster (`https://elasticsearch.aonprd.com/`) and regenerates `frontend/src/data/srdRemasterData.json`:
  ```bash
  python aon_scraper/scraper.py builder
  python scripts/compile_aon_data.py
  ```
  *(Use `python aon_scraper/scraper.py all` to fetch all 22 categories.)*

---

## 🛠️ Developer & Technical Reference

<details>
<summary><b>🏗️ System Architecture Diagram</b></summary>

```mermaid
flowchart TD
    User["User Chat / Tactical Prompt"] --> Drawer["React Frontend (Vite)"]

    subgraph Client ["Frontend (frontend/dist/)"]
        Drawer --> ContextPayload["Context Builder:\n- On-Screen Character State (optional)\n- Custom Persona Prompt\n- RAG Toggle"]
    end

    ContextPayload --> API["FastAPI Backend (backend/api.py)"]

    subgraph Server ["Backend (Python)"]
        API --> RAGCheck{"RAG Enabled?"}
        RAGCheck -->|Yes| KnowledgeService["KnowledgeService:\n- Chunking & Lexical Retrieval\n- data/knowledge_vectors.json"]
        RAGCheck -->|No| PromptBuilder["Prompt & Rules Context Builder"]

        KnowledgeService --> PromptBuilder

        PromptBuilder --> Engine{"DualModelService"}
        Engine -->|Optional Local GGUF| HF["llama-cpp-python / Transformers\n(Llama 3.2 3B / PathfinderAI 32B)"]
        Engine -->|Default Standard Mode| LocalEngine["Zero-Latency PF2e Rules & Tactics Engine"]

        HF --> Formatter["Response & Action Formatter"]
        LocalEngine --> Formatter
    end

    Formatter --> Response["JSON Response:\n- Advice / Rules Explanation\n- One-Click Character Actions"]
    Response --> Drawer
```

</details>

<details>
<summary><b>💻 Frontend Development Mode (Editing React UI)</b></summary>

Node.js is **not** needed to run the app (prebuilt production assets are tracked in `frontend/dist/`). To edit the React source code:

```bash
cd frontend
npm install
npm run dev       # Hot-reload dev server at http://localhost:5173
```

When finished, lint and rebuild `frontend/dist/` so FastAPI serves your changes:
```bash
npm run lint
npm run build
```

</details>

<details>
<summary><b>🧪 Running the Test Suite, Security Audit & CLI Tools</b></summary>

All backend tests run cleanly in Standard Mode without requiring PyTorch or LangChain:

```bash
python -m scripts.test_parser      # Natural-language intent parser
python -m scripts.test_builder     # Level 1-20 character builder & rules
python -m scripts.test_feats_api   # API, Excel feats, HF token, security headers
python -m scripts.test_interpret   # AI prompt interpretation & action triggers
```

**Security Vulnerability Audit (`pip-audit`):**
```bash
python verify_packages.py requirements.txt
```

**CLI Knowledge Ingestion & LoRA Template (`train_lora.py`):**
```bash
python train_lora.py --file data/my_homebrew_rules.txt --chunk_size 500
python train_lora.py --file data/my_homebrew_rules.txt --mode fine_tune
```

</details>

<details>
<summary><b>📡 REST API Endpoints</b></summary>

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Service health check |
| `GET` | `/api/auth/me` | Check signed-in user status, DB backend, and 3-character slot usage |
| `POST` | `/api/auth/register` / `/api/auth/login` / `/api/auth/logout` | Create account, sign in (`scrypt` + `HttpOnly` DB session cookie), or sign out |
| `GET` / `POST` / `PUT` / `DELETE` | `/api/characters` (`/api/characters/{char_id}`) | List, save (max 3 per user), update, or delete saved characters in PostgreSQL / SQLite |
| `GET` | `/api/model/status` | Engine status, GPU/CPU telemetry, storage info, masked HF token status |
| `POST` | `/api/model/load` | Download and load an optional local GGUF model |
| `POST` | `/api/model/storage-config` | Set custom model storage directory (localhost-only by default) |
| `POST` | `/api/model/compute-mode` | Toggle local model execution between CPU Mode and CUDA GPU Mode |
| `GET` / `POST` / `DELETE` | `/api/model/hf-token` | Check masked status, save/verify, or disconnect Hugging Face Read token |
| `POST` | `/api/chat` | Conversational co-pilot with on-screen character context & RAG toggle |
| `POST` | `/api/tactics/advise` | Combat tactical advisor with executable dice roll actions |
| `POST` | `/api/character/generate` | Build a complete Level 1–20 PF2e character (alias: `/api/character/build`) |
| `GET` | `/api/feats/template` | Download `.xlsx` spreadsheet template for custom homebrew feats |
| `POST` | `/api/feats/upload-excel` | Upload custom feats `.xlsx` spreadsheet into builder & RAG memory |
| `GET` / `DELETE` | `/api/feats/custom` (`/api/feats/custom/{feat_id}`) | List or delete custom homebrew feats |
| `POST` | `/api/feats/clear` | Clear all custom homebrew feats |
| `POST` | `/api/knowledge/ingest` | Chunk and store custom `.txt` / `.md` knowledge in RAG memory |
| `GET` | `/api/knowledge/documents` | List ingested knowledge documents |
| `POST` | `/api/knowledge/search` | Search ingested knowledge chunks |

</details>

<details>
<summary><b>📁 Repository Directory Structure</b></summary>

```text
pathfinder_character_creator/
├── backend/
│   ├── api.py                      # FastAPI endpoints & safe static serving of frontend/dist/
│   ├── character_builder.py        # PF2e Remaster Level 1–20 generator & intent parser
│   ├── feat_excel_service.py       # Custom feats .xlsx template generator & streaming parser
│   ├── knowledge_service.py        # Local RAG chunking & retrieval store
│   └── model_service.py            # Zero-Latency PF2e engine + optional local GGUF inference
├── frontend/
│   ├── src/
│   │   ├── components/             # Sheet, Build, Feats, Spells, Gear, Lore, Tactics, AI Studio, Chat, Dice
│   │   ├── data/                   # Compiled AoN Remaster dataset (srdRemasterData.json)
│   │   ├── utils/                  # Pathbuilder 2e JSON adapter
│   │   └── App.jsx                 # Main React app controller
│   └── dist/                       # Pre-compiled production frontend (ready to run without Node.js)
├── aon_scraper/                    # Archives of Nethys Elasticsearch scraper
├── data/                           # Local RAG vectors, custom feats, Excel template (hf_token.json gitignored)
├── scripts/                        # Sync PFSRD2 rules, compile AoN data, and test suite
├── installer/                      # Optional Windows GUI launcher, Inno Setup script & release workflow template
├── Dockerfile & docker-compose.yml # Multi-stage production container build
├── docker-compose.gpu.yml          # Optional NVIDIA GPU passthrough override
├── .env.example                    # Documented configuration template (auto-copied to local .env)
├── requirements.txt                # Lightweight Standard Mode Python dependencies (0 CVEs)
├── requirements-ai.txt             # Optional local PyTorch / Transformers / GGUF AI extras
├── run_app.py                      # Main FastAPI/Uvicorn server entry point
├── run_local.bat / run_local.sh    # 1-click native Python launchers (Windows, macOS, Linux)
├── run_docker.bat / run_docker.sh  # 1-click Docker launchers (reads AI_MODE from .env)
├── verify_packages.py              # pip-audit vulnerability check script
├── train_lora.py                   # CLI RAG ingestion & LoRA fine-tuning template
└── AGENTS.md                       # Codebase map & Graphify knowledge-graph guide
```

</details>

---

## 📜 Licensing, Model References & Legal Notices

This project is open-source software licensed under the **[Apache License 2.0](LICENSE)**. Full third-party attributions are documented in [NOTICE](NOTICE).

<details>
<summary><b>🤖 Optional Local Model References & Specifications</b></summary>

| Model Role | Hugging Face Repository | Original Base Model | Author / Quantizer | License | Quantization |
|---|---|---|---|---|---|
| **Conversational Co-Pilot** | [`bartowski/Llama-3.2-3B-Instruct-GGUF`](https://huggingface.co/bartowski/Llama-3.2-3B-Instruct-GGUF) | [`meta-llama/Llama-3.2-3B-Instruct`](https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct) | Meta Platforms, Inc. / bartowski | [Meta Llama 3.2 Community License](https://www.llama.com/llama3/license/) | `Llama-3.2-3B-Instruct-Q4_K_M.gguf` (~2.2 GB) |
| **Pathfinder Specialist** | [`mradermacher/PathfinderAI-GGUF`](https://huggingface.co/mradermacher/PathfinderAI-GGUF) | Qwen 2.5 / QwQ 32B (PF2e fine-tuned) | Alibaba Cloud / mradermacher | [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0) | `PathfinderAI.Q4_K_M.gguf` (~18.5 GB) |

</details>

### Legal & Community Use Notices

- **Paizo Inc. Community Use Policy:** This application uses trademarks and/or copyrights owned by **Paizo Inc.**, used under Paizo's Community Use Policy ([paizo.com/communityuse](https://paizo.com/communityuse)). We are expressly prohibited from charging you to use or access this content. This application is not published, endorsed, or specifically approved by Paizo. *Pathfinder*, the *Pathfinder logo*, *Pathfinder Roleplaying Game*, *Pathfinder Adventure Path*, and *Paizo* are registered trademarks of Paizo Inc. Pathfinder 2e (Remaster) rules are published under the **Open RPG Creative (ORC) License** and/or **Open Game License (OGL)**.
- **Meta Llama 3.2 Notice:** Built with Llama 3.2. Llama 3.2 is licensed under the [Meta Llama 3.2 Community License Agreement](https://www.llama.com/llama3/license/), Copyright © Meta Platforms, Inc. All Rights Reserved, and subject to the [Llama Acceptable Use Policy](https://www.llama.com/llama3/use-policy/).
- **PathfinderAI Specialist Notice:** Based on the Qwen 2.5 architecture (Alibaba Cloud / Qwen Team) and quantized by `mradermacher` under the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0).
- **Archives of Nethys Scraper & PFSRD2 Data Attribution:** Data extraction includes code adapted from [LukasParke/archives-of-nethys-scraper](https://github.com/LukasParke/archives-of-nethys-scraper) (MIT License, Copyright © 2024 Lukas Parke) and rules sync support for [devonjones/PFSRD2-Data](https://github.com/devonjones/PFSRD2-Data).

---

## 🤝 Contributing

Contributions, bug reports, and feature ideas are always welcome!
1. Fork the repository.
2. Create a feature branch (`git checkout -b feature/my-improvement`).
3. Commit your changes (`git commit -m "Add my improvement"`).
4. Push to your branch and open a Pull Request.

---

<div align="center">
  Forged with ⚔️ for Pathfinder 2e players and Game Masters worldwide.
</div>
