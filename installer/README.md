# Pathfinder 2e Windows Native Installers & Launchers

This directory contains the tools and sources for the Windows native executable installer and companion launcher for **Pathfinder 2e Character Forge & AI Studio**.

Pre-built Windows `.exe` binaries and portable ZIPs can be published automatically on **GitHub Releases** (using the workflow template in `installer/github-release-workflow.yml`) rather than committed to Git source control. You can also compile them locally anytime by running `installer\build_installers.bat`.

---

## 📦 What Was Created

| File | Type | Description |
|---|---|---|
| `Install_Prerequisites.exe` (Root) | Windows GUI Application | Detects, downloads, and silently installs Python 3.11 (64-bit), Microsoft Visual C++ Redistributable, sets up the virtual environment (`venv`), installs lightweight Standard Mode `requirements.txt` (with optional opt-in CUDA/PyTorch LLM extras), and creates Desktop shortcuts. |
| `Launch_Pathfinder.exe` (Root) | Windows Tray Application | Starts the backend server silently in the background (logging output to `server.log`), waits for `localhost:8000/api/health` to respond, automatically opens your default browser, and sits in the system tray with handy controls. |
| `installer/Setup_Prerequisites.cs` | C# Source Code | Source code for the prerequisites installer GUI. |
| `installer/Launch_Pathfinder.cs` | C# Source Code | Source code for the background launcher. |
| `installer/app.ico` | Windows Multi-Icon | Multi-resolution Windows icon (16x16 to 256x256) embedded in both executables. |
| `installer/build_installers.bat` | Build Script | One-click script to recompile the `.exe` files anytime using the built-in Windows C# compiler (`csc.exe`). |
| `installer/Pathfinder_Setup.iss` | Inno Setup Script | Optional script to build a standalone single-file distribution setup installer. |

---

## 🚀 How to Use

### 1. First-Time Setup on Any Windows PC
Simply double-click:
```
Install_Prerequisites.exe
```
The installer GUI will open:
1. It automatically inspects your system for:
   - **Python 3.10+ (64-bit)**
   - **Microsoft Visual C++ 2015–2022 (x64)**
   - **NVIDIA CUDA GPU Hardware**
   - **Virtual Environment (`venv`)**
   - **Python Dependencies (`requirements.txt`)**
2. Click **⚡ Install All Prerequisites**.
3. It will download and install missing components, build the Python environment, configure CUDA if supported, and generate a Desktop shortcut.
4. When finished, click **🚀 Launch App**.

### 2. Daily Use
Double-click:
```
Launch_Pathfinder.exe
```
- Starts the server quietly without an annoying terminal window.
- Automatically launches your browser to `http://localhost:8000`.
- Stays accessible in the Windows Notification Area (System Tray) where you can right-click to open API documentation or stop the server.
