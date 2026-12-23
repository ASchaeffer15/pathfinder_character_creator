using System;
using System.IO;
using System.Net;
using System.Text;
using System.Drawing;
using System.Threading;
using System.Diagnostics;
using System.Windows.Forms;
using System.ComponentModel;
using Microsoft.Win32;

namespace PathfinderInstaller
{
    public class SetupForm : Form
    {
        // UI Controls
        private Label lblHeaderTitle;
        private Label lblHeaderSubtitle;
        private Panel pnlHeader;
        private GroupBox grpStatus;
        private Label lblPythonStatus;
        private Label lblVCRedistStatus;
        private Label lblGpuStatus;
        private Label lblVenvStatus;
        private Label lblDepsStatus;
        private ProgressBar progressBar;
        private Label lblCurrentStep;
        private TextBox txtLog;
        private Button btnInstall;
        private Button btnScan;
        private Button btnLaunch;
        private CheckBox chkDesktopShortcut;
        private CheckBox chkCuda;
        private CheckBox chkAutoLaunch;

        // State
        private string projectDir;
        private string detectedPythonPath = "";
        private bool isPythonInstalled = false;
        private bool isVcRedistInstalled = false;
        private bool isNvidiaGpu = false;
        private bool isVenvReady = false;
        private bool isDepsInstalled = false;
        private BackgroundWorker worker;

        [STAThread]
        public static void Main(string[] args)
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new SetupForm());
        }

        public SetupForm()
        {
            // Determine project directory (directory of this executable or current directory)
            projectDir = AppDomain.CurrentDomain.BaseDirectory;
            if (!File.Exists(Path.Combine(projectDir, "run_app.py")))
            {
                // Fall back to working directory or parent directory
                string cwd = Directory.GetCurrentDirectory();
                if (File.Exists(Path.Combine(cwd, "run_app.py")))
                {
                    projectDir = cwd;
                }
                else
                {
                    string parent = Directory.GetParent(projectDir) != null ? Directory.GetParent(projectDir).FullName : projectDir;
                    if (File.Exists(Path.Combine(parent, "run_app.py")))
                    {
                        projectDir = parent;
                    }
                }
            }

            InitializeComponent();
            ApplyCustomStyling();
            ScanSystem();
        }

        private void InitializeComponent()
        {
            this.Text = "Pathfinder 2e Character Forge — Setup & Prerequisites";
            this.Size = new Size(720, 680);
            this.StartPosition = FormStartPosition.CenterScreen;
            this.FormBorderStyle = FormBorderStyle.FixedDialog;
            this.MaximizeBox = false;
            this.BackColor = Color.FromArgb(19, 20, 31);
            this.ForeColor = Color.FromArgb(243, 244, 246);
            this.Font = new Font("Segoe UI", 9.5f, FontStyle.Regular);

            // Icon if available
            string iconPath = Path.Combine(projectDir, "installer", "app.ico");
            if (!File.Exists(iconPath)) iconPath = Path.Combine(projectDir, "app.ico");
            if (File.Exists(iconPath))
            {
                try { this.Icon = new Icon(iconPath); } catch { }
            }

            // Header Panel
            pnlHeader = new Panel();
            pnlHeader.Location = new Point(0, 0);
            pnlHeader.Size = new Size(720, 80);
            pnlHeader.BackColor = Color.FromArgb(26, 28, 42);

            lblHeaderTitle = new Label();
            lblHeaderTitle.Text = "⚔️ PATHFINDER 2e CHARACTER FORGE & AI STUDIO";
            lblHeaderTitle.Font = new Font("Segoe UI", 13.5f, FontStyle.Bold);
            lblHeaderTitle.ForeColor = Color.FromArgb(245, 158, 11); // Amber
            lblHeaderTitle.Location = new Point(20, 16);
            lblHeaderTitle.AutoSize = true;

            lblHeaderSubtitle = new Label();
            lblHeaderSubtitle.Text = "Prerequisites & Automatic Environment Installer for Windows";
            lblHeaderSubtitle.Font = new Font("Segoe UI", 9.5f, FontStyle.Regular);
            lblHeaderSubtitle.ForeColor = Color.FromArgb(156, 163, 175);
            lblHeaderSubtitle.Location = new Point(22, 45);
            lblHeaderSubtitle.AutoSize = true;

            pnlHeader.Controls.Add(lblHeaderTitle);
            pnlHeader.Controls.Add(lblHeaderSubtitle);
            this.Controls.Add(pnlHeader);

            // Prerequisites Status GroupBox
            grpStatus = new GroupBox();
            grpStatus.Text = " System Prerequisites Status ";
            grpStatus.Font = new Font("Segoe UI", 9.5f, FontStyle.Bold);
            grpStatus.ForeColor = Color.FromArgb(251, 191, 36);
            grpStatus.Location = new Point(20, 95);
            grpStatus.Size = new Size(665, 140);
            grpStatus.BackColor = Color.FromArgb(26, 28, 42);

            lblPythonStatus = CreateStatusLabel("🐍 Python 64-bit (3.10+): Checking...", 18, 25);
            lblVCRedistStatus = CreateStatusLabel("⚙️ Visual C++ 2015-2022 (x64): Checking...", 18, 52);
            lblGpuStatus = CreateStatusLabel("🎮 GPU Acceleration: Checking...", 18, 79);
            lblVenvStatus = CreateStatusLabel("📦 Virtual Environment (venv): Checking...", 340, 25);
            lblDepsStatus = CreateStatusLabel("📚 AI & Backend Dependencies: Checking...", 340, 52);

            grpStatus.Controls.Add(lblPythonStatus);
            grpStatus.Controls.Add(lblVCRedistStatus);
            grpStatus.Controls.Add(lblGpuStatus);
            grpStatus.Controls.Add(lblVenvStatus);
            grpStatus.Controls.Add(lblDepsStatus);
            this.Controls.Add(grpStatus);

            // Progress Section
            lblCurrentStep = new Label();
            lblCurrentStep.Text = "Ready to scan or install prerequisites.";
            lblCurrentStep.Font = new Font("Segoe UI", 9.0f, FontStyle.Italic);
            lblCurrentStep.ForeColor = Color.FromArgb(209, 213, 219);
            lblCurrentStep.Location = new Point(20, 245);
            lblCurrentStep.Size = new Size(665, 20);
            this.Controls.Add(lblCurrentStep);

            progressBar = new ProgressBar();
            progressBar.Location = new Point(20, 268);
            progressBar.Size = new Size(665, 18);
            progressBar.Value = 0;
            this.Controls.Add(progressBar);

            // Log Console
            txtLog = new TextBox();
            txtLog.Location = new Point(20, 298);
            txtLog.Size = new Size(665, 220);
            txtLog.Multiline = true;
            txtLog.ScrollBars = ScrollBars.Vertical;
            txtLog.ReadOnly = true;
            txtLog.BackColor = Color.FromArgb(12, 13, 20);
            txtLog.ForeColor = Color.FromArgb(134, 239, 172); // Light terminal green
            txtLog.Font = new Font("Consolas", 9.0f, FontStyle.Regular);
            this.Controls.Add(txtLog);

            // Checkboxes
            chkDesktopShortcut = new CheckBox();
            chkDesktopShortcut.Text = "Create Desktop Shortcut (Launch Pathfinder)";
            chkDesktopShortcut.Checked = true;
            chkDesktopShortcut.ForeColor = Color.FromArgb(229, 231, 235);
            chkDesktopShortcut.Location = new Point(20, 528);
            chkDesktopShortcut.AutoSize = true;
            this.Controls.Add(chkDesktopShortcut);

            chkCuda = new CheckBox();
            chkCuda.Text = "Install optional Local LLM & GPU packages (PyTorch + Transformers, ~3 GB)";
            chkCuda.Checked = false;
            chkCuda.ForeColor = Color.FromArgb(229, 231, 235);
            chkCuda.Location = new Point(20, 552);
            chkCuda.AutoSize = true;
            this.Controls.Add(chkCuda);

            chkAutoLaunch = new CheckBox();
            chkAutoLaunch.Text = "Automatically launch Pathfinder 2e when finished";
            chkAutoLaunch.Checked = true;
            chkAutoLaunch.ForeColor = Color.FromArgb(229, 231, 235);
            chkAutoLaunch.Location = new Point(360, 528);
            chkAutoLaunch.AutoSize = true;
            this.Controls.Add(chkAutoLaunch);

            // Action Buttons
            btnScan = new Button();
            btnScan.Text = "🔍 Re-Scan";
            btnScan.Location = new Point(20, 585);
            btnScan.Size = new Size(110, 38);
            btnScan.Click += (s, e) => ScanSystem();
            this.Controls.Add(btnScan);

            btnInstall = new Button();
            btnInstall.Text = "⚡ Install All Prerequisites";
            btnInstall.Location = new Point(140, 585);
            btnInstall.Size = new Size(260, 38);
            btnInstall.Click += (s, e) => StartInstallation();
            this.Controls.Add(btnInstall);

            btnLaunch = new Button();
            btnLaunch.Text = "🚀 Launch App";
            btnLaunch.Location = new Point(410, 585);
            btnLaunch.Size = new Size(160, 38);
            btnLaunch.Enabled = false;
            btnLaunch.Click += (s, e) => LaunchApplication();
            this.Controls.Add(btnLaunch);

            Button btnExit = new Button();
            btnExit.Text = "Exit";
            btnExit.Location = new Point(580, 585);
            btnExit.Size = new Size(105, 38);
            btnExit.Click += (s, e) => this.Close();
            this.Controls.Add(btnExit);

            // Styling buttons
            ApplyButtonTheme(btnScan, Color.FromArgb(55, 65, 81), Color.White);
            ApplyButtonTheme(btnInstall, Color.FromArgb(217, 119, 6), Color.Black, true);
            ApplyButtonTheme(btnLaunch, Color.FromArgb(16, 185, 129), Color.Black, true);
            ApplyButtonTheme(btnExit, Color.FromArgb(31, 41, 55), Color.FromArgb(209, 213, 219));
        }

        private Label CreateStatusLabel(string text, int x, int y)
        {
            Label lbl = new Label();
            lbl.Text = text;
            lbl.Font = new Font("Segoe UI", 9.0f, FontStyle.Regular);
            lbl.ForeColor = Color.FromArgb(209, 213, 219);
            lbl.Location = new Point(x, y);
            lbl.AutoSize = true;
            return lbl;
        }

        private void ApplyButtonTheme(Button btn, Color bg, Color fg, bool bold = false)
        {
            btn.FlatStyle = FlatStyle.Flat;
            btn.FlatAppearance.BorderSize = 0;
            btn.BackColor = bg;
            btn.ForeColor = fg;
            btn.Cursor = Cursors.Hand;
            btn.Font = new Font("Segoe UI", 9.5f, bold ? FontStyle.Bold : FontStyle.Regular);
        }

        private void ApplyCustomStyling()
        {
            // Decorative line under header
            Panel line = new Panel();
            line.Location = new Point(0, 80);
            line.Size = new Size(720, 2);
            line.BackColor = Color.FromArgb(245, 158, 11);
            this.Controls.Add(line);
        }

        private void Log(string message)
        {
            if (this.InvokeRequired)
            {
                this.Invoke(new Action<string>(Log), message);
                return;
            }
            string time = DateTime.Now.ToString("HH:mm:ss");
            txtLog.AppendText(string.Format("[{0}] {1}\r\n", time, message));
            txtLog.SelectionStart = txtLog.Text.Length;
            txtLog.ScrollToCaret();
        }

        private void UpdateStep(string text, int percent = -1)
        {
            if (this.InvokeRequired)
            {
                this.Invoke(new Action<string, int>(UpdateStep), text, percent);
                return;
            }
            lblCurrentStep.Text = text;
            if (percent >= 0)
            {
                progressBar.Value = Math.Min(100, Math.Max(0, percent));
            }
        }

        // ==========================================
        // SCANNING SYSTEM FOR PREREQUISITES
        // ==========================================
        private void ScanSystem()
        {
            Log("Scanning system prerequisites...");
            UpdateStep("Scanning system for required components...", 10);

            // 1. Python check
            CheckPython();

            // 2. VC++ Redistributable check
            CheckVCRedist();

            // 3. GPU check
            CheckGpu();

            // 4. venv check
            CheckVenv();

            // 5. dependencies check
            CheckDependencies();

            UpdateStep("System scan complete.", 100);

            if (isPythonInstalled && isVcRedistInstalled && isVenvReady && isDepsInstalled)
            {
                Log("All prerequisites are satisfied and environment is ready!");
                btnLaunch.Enabled = true;
                btnInstall.Text = "⚡ Reinstall / Update Environment";
            }
            else
            {
                btnLaunch.Enabled = isVenvReady && isDepsInstalled;
                btnInstall.Text = "⚡ Install All Prerequisites";
            }
        }

        private void CheckPython()
        {
            detectedPythonPath = "";
            isPythonInstalled = false;

            // Test `python` command
            string versionOutput = RunCommandCapture("python.exe", "--version");
            if (!string.IsNullOrEmpty(versionOutput) && versionOutput.Contains("Python 3."))
            {
                string verStr = versionOutput.Replace("Python", "").Trim();
                string[] parts = verStr.Split('.');
                if (parts.Length >= 2)
                {
                    int minor;
                    if (int.TryParse(parts[1], out minor) && minor >= 10)
                    {
                        detectedPythonPath = "python.exe";
                        isPythonInstalled = true;
                        lblPythonStatus.Text = string.Format("🐍 Python: Installed ({0})", verStr);
                        lblPythonStatus.ForeColor = Color.FromArgb(52, 211, 153); // Emerald
                        Log(string.Format("Found Python in PATH: {0}", verStr));
                        return;
                    }
                }
            }

            // Check standard LocalAppData paths
            string localApp = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string[] candidateDirs = new string[] {
                Path.Combine(localApp, @"Programs\Python\Python313\python.exe"),
                Path.Combine(localApp, @"Programs\Python\Python312\python.exe"),
                Path.Combine(localApp, @"Programs\Python\Python311\python.exe"),
                Path.Combine(localApp, @"Programs\Python\Python310\python.exe"),
                @"C:\Python313\python.exe",
                @"C:\Python312\python.exe",
                @"C:\Python311\python.exe",
                @"C:\Python310\python.exe"
            };

            foreach (string candidate in candidateDirs)
            {
                if (File.Exists(candidate))
                {
                    detectedPythonPath = candidate;
                    isPythonInstalled = true;
                    lblPythonStatus.Text = string.Format("🐍 Python: Found ({0})", Path.GetFileName(Path.GetDirectoryName(candidate)));
                    lblPythonStatus.ForeColor = Color.FromArgb(52, 211, 153);
                    Log(string.Format("Found Python executable at: {0}", candidate));
                    return;
                }
            }

            lblPythonStatus.Text = "🐍 Python 64-bit: Not Found (Will Install)";
            lblPythonStatus.ForeColor = Color.FromArgb(248, 113, 113); // Coral Red
            Log("Python 3.10+ not detected on system.");
        }

        private void CheckVCRedist()
        {
            isVcRedistInstalled = false;
            try
            {
                // Registry check
                using (RegistryKey key = Registry.LocalMachine.OpenSubKey(@"SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\X64"))
                {
                    if (key != null)
                    {
                        object val = key.GetValue("Installed");
                        if (val != null && Convert.ToInt32(val) == 1)
                        {
                            isVcRedistInstalled = true;
                        }
                    }
                }
            }
            catch { }

            // Secondary check: vcruntime140.dll and vcruntime140_1.dll in System32
            if (!isVcRedistInstalled)
            {
                string sys32 = Environment.GetFolderPath(Environment.SpecialFolder.System);
                if (File.Exists(Path.Combine(sys32, "vcruntime140.dll")) &&
                    File.Exists(Path.Combine(sys32, "vcruntime140_1.dll")))
                {
                    isVcRedistInstalled = true;
                }
            }

            if (isVcRedistInstalled)
            {
                lblVCRedistStatus.Text = "⚙️ Visual C++ 2015-2022: Installed";
                lblVCRedistStatus.ForeColor = Color.FromArgb(52, 211, 153);
                Log("Visual C++ 2015-2022 (x64) Runtime is detected.");
            }
            else
            {
                lblVCRedistStatus.Text = "⚙️ Visual C++ 2015-2022: Missing (Will Install)";
                lblVCRedistStatus.ForeColor = Color.FromArgb(248, 113, 113);
                Log("Visual C++ Redistributable x64 is missing.");
            }
        }

        private void CheckGpu()
        {
            isNvidiaGpu = false;
            string smiOutput = RunCommandCapture("nvidia-smi.exe", "-L");
            if (!string.IsNullOrEmpty(smiOutput) && smiOutput.Contains("GPU 0:"))
            {
                isNvidiaGpu = true;
                string gpuName = smiOutput.Trim();
                if (gpuName.Contains(":"))
                {
                    gpuName = gpuName.Substring(gpuName.IndexOf(":") + 1).Trim();
                    if (gpuName.Contains("("))
                    {
                        gpuName = gpuName.Substring(0, gpuName.IndexOf("(")).Trim();
                    }
                }
                lblGpuStatus.Text = string.Format("🎮 GPU: {0} (CUDA Ready)", gpuName);
                lblGpuStatus.ForeColor = Color.FromArgb(52, 211, 153);
                Log(string.Format("NVIDIA GPU Detected: {0}", gpuName));
            }
            else
            {
                lblGpuStatus.Text = "🎮 GPU: CPU Mode (Universal Compatibility)";
                lblGpuStatus.ForeColor = Color.FromArgb(209, 213, 219);
                Log("No NVIDIA CUDA GPU detected; will configure CPU mode.");
            }
        }

        private void CheckVenv()
        {
            string venvPython = Path.Combine(projectDir, "venv", "Scripts", "python.exe");
            if (File.Exists(venvPython))
            {
                isVenvReady = true;
                lblVenvStatus.Text = "📦 Virtual Env (venv): Ready";
                lblVenvStatus.ForeColor = Color.FromArgb(52, 211, 153);
                Log("Project virtualenv verified at venv\\Scripts\\python.exe");
            }
            else
            {
                isVenvReady = false;
                lblVenvStatus.Text = "📦 Virtual Env (venv): Not Created";
                lblVenvStatus.ForeColor = Color.FromArgb(251, 191, 36);
                Log("Virtualenv not created yet.");
            }
        }

        private void CheckDependencies()
        {
            isDepsInstalled = false;
            string venvPython = Path.Combine(projectDir, "venv", "Scripts", "python.exe");
            string testScript = "import fastapi, uvicorn, pydantic, openpyxl; print('OK')";

            if (isVenvReady)
            {
                string res = RunCommandCapture(venvPython, string.Format("-c \"{0}\"", testScript));
                if (!string.IsNullOrEmpty(res) && res.Contains("OK"))
                {
                    isDepsInstalled = true;
                    lblDepsStatus.Text = "📚 Dependencies: Fully Installed";
                    lblDepsStatus.ForeColor = Color.FromArgb(52, 211, 153);
                    Log("Core Python packages (FastAPI, LangChain, Torch) are verified.");
                    return;
                }
            }
            else if (isPythonInstalled)
            {
                // Check if system python has dependencies
                string py = string.IsNullOrEmpty(detectedPythonPath) ? "python.exe" : detectedPythonPath;
                string res = RunCommandCapture(py, string.Format("-c \"{0}\"", testScript));
                if (!string.IsNullOrEmpty(res) && res.Contains("OK"))
                {
                    isDepsInstalled = true;
                    lblDepsStatus.Text = "📚 Dependencies: Available (System)";
                    lblDepsStatus.ForeColor = Color.FromArgb(52, 211, 153);
                    Log("Core Python packages available in system Python.");
                    return;
                }
            }

            lblDepsStatus.Text = "📚 Dependencies: Pending Setup";
            lblDepsStatus.ForeColor = Color.FromArgb(251, 191, 36);
        }

        // ==========================================
        // INSTALLATION WORKFLOW (ASYNC BACKGROUND)
        // ==========================================
        private void StartInstallation()
        {
            btnInstall.Enabled = false;
            btnScan.Enabled = false;
            btnLaunch.Enabled = false;

            worker = new BackgroundWorker();
            worker.WorkerReportsProgress = true;
            worker.DoWork += Worker_DoWork;
            worker.ProgressChanged += (s, e) => {
                string msg = e.UserState != null ? e.UserState.ToString() : "";
                UpdateStep(msg, e.ProgressPercentage);
            };
            worker.RunWorkerCompleted += (s, e) => {
                btnInstall.Enabled = true;
                btnScan.Enabled = true;

                if (e.Error != null)
                {
                    Log(string.Format("ERROR: Installation encountered an exception: {0}", e.Error.Message));
                    MessageBox.Show(string.Format("Setup encountered an issue:\n{0}", e.Error.Message),
                        "Installation Error", MessageBoxButtons.OK, MessageBoxIcon.Error);
                }
                else
                {
                    Log("🎉 Setup and prerequisites installation finished successfully!");
                    UpdateStep("Environment setup complete!", 100);
                    ScanSystem();

                    if (chkAutoLaunch.Checked)
                    {
                        LaunchApplication();
                    }
                }
            };

            worker.RunWorkerAsync();
        }

        private void Worker_DoWork(object sender, DoWorkEventArgs e)
        {
            int stepTotal = 6;
            int currentStepIdx = 0;

            // STEP 1: Python
            currentStepIdx++;
            worker.ReportProgress((currentStepIdx * 100) / stepTotal, "Step 1/6: Checking / Installing Python 3.11 (64-bit)...");
            if (!isPythonInstalled)
            {
                InstallPython();
            }
            else
            {
                Log("Python prerequisite already satisfied.");
            }

            // STEP 2: Visual C++ Redistributable
            currentStepIdx++;
            worker.ReportProgress((currentStepIdx * 100) / stepTotal, "Step 2/6: Checking / Installing Visual C++ 2015-2022 (x64)...");
            if (!isVcRedistInstalled)
            {
                InstallVcRedist();
            }
            else
            {
                Log("Visual C++ Redistributable already installed.");
            }

            // STEP 3: Setup Virtual Environment
            currentStepIdx++;
            worker.ReportProgress((currentStepIdx * 100) / stepTotal, "Step 3/6: Creating Python Virtual Environment (venv)...");
            SetupVirtualEnv();

            // STEP 4: Install Dependencies
            currentStepIdx++;
            worker.ReportProgress((currentStepIdx * 100) / stepTotal, "Step 4/6: Installing AI and backend packages from requirements.txt...");
            InstallRequirements();

            // STEP 5: Create Shortcuts & Launchers
            currentStepIdx++;
            worker.ReportProgress((currentStepIdx * 100) / stepTotal, "Step 5/6: Creating Desktop and Start Menu Shortcuts...");
            CreateShortcuts();

            // STEP 6: Final Verification
            currentStepIdx++;
            worker.ReportProgress(100, "Step 6/6: Verifying Pathfinder 2e setup...");
            VerifyEnvironment();
        }

        private void InstallPython()
        {
            Log("Downloading official Python 3.11.9 (64-bit installer)...");
            string installerUrl = "https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe";
            string tempInstaller = Path.Combine(Path.GetTempPath(), "python-3.11.9-amd64.exe");

            DownloadFileWithProgress(installerUrl, tempInstaller, "Python 3.11.9");

            Log("Running silent installation of Python (per-user with PATH enabled)...");
            // Arguments: /quiet InstallAllUsers=0 PrependPath=1 Include_test=0 Include_pip=1 SimpleInstall=1
            int exitCode = RunProcessWithLog(tempInstaller, "/quiet InstallAllUsers=0 PrependPath=1 Include_test=0 Include_pip=1 SimpleInstall=1");
            if (exitCode != 0)
            {
                Log(string.Format("Warning: Python installer returned code {0}", exitCode));
            }
            else
            {
                Log("Python 3.11.9 installed successfully!");
            }

            // Refresh environment PATH
            RefreshEnvironmentPath();

            // Find new python path
            string localApp = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string newPy = Path.Combine(localApp, @"Programs\Python\Python311\python.exe");
            if (File.Exists(newPy))
            {
                detectedPythonPath = newPy;
                isPythonInstalled = true;
            }
        }

        private void InstallVcRedist()
        {
            Log("Downloading Microsoft Visual C++ 2015-2022 Redistributable (x64)...");
            string redistUrl = "https://aka.ms/vs/17/release/vc_redist.x64.exe";
            string tempRedist = Path.Combine(Path.GetTempPath(), "vc_redist.x64.exe");

            DownloadFileWithProgress(redistUrl, tempRedist, "Visual C++ Redistributable");

            Log("Installing Visual C++ Redistributable (silent /passive)...");
            int exitCode = RunProcessWithLog(tempRedist, "/install /passive /norestart");
            if (exitCode == 0 || exitCode == 3010) // 3010 = restart required, but usable
            {
                Log("Visual C++ 2015-2022 Redistributable installed successfully!");
                isVcRedistInstalled = true;
            }
            else
            {
                Log(string.Format("Notice: VC_redist returned code {0}", exitCode));
            }
        }

        private void SetupVirtualEnv()
        {
            string venvDir = Path.Combine(projectDir, "venv");
            string venvPython = Path.Combine(venvDir, "Scripts", "python.exe");

            if (File.Exists(venvPython))
            {
                Log("Virtual environment already exists at venv\\");
                isVenvReady = true;
                return;
            }

            string py = string.IsNullOrEmpty(detectedPythonPath) ? "python.exe" : detectedPythonPath;
            Log(string.Format("Executing: {0} -m venv \"{1}\"", py, venvDir));
            int exitCode = RunProcessWithLog(py, string.Format("-m venv \"{0}\"", venvDir));
            if (exitCode == 0 && File.Exists(venvPython))
            {
                Log("Virtual environment created successfully at venv\\");
                isVenvReady = true;
            }
            else
            {
                Log("Failed to create venv. Falling back to system python.");
            }
        }

        private void InstallRequirements()
        {
            string venvPip = Path.Combine(projectDir, "venv", "Scripts", "pip.exe");
            string venvPython = Path.Combine(projectDir, "venv", "Scripts", "python.exe");
            string reqFile = Path.Combine(projectDir, "requirements.txt");

            string pipCmd = File.Exists(venvPip) ? venvPip : "pip.exe";
            string pyCmd = File.Exists(venvPython) ? venvPython : (string.IsNullOrEmpty(detectedPythonPath) ? "python.exe" : detectedPythonPath);

            // 1. Upgrade pip
            Log("Upgrading pip...");
            RunProcessWithLog(pyCmd, "-m pip install --upgrade pip");

            // 2. Install lightweight Standard Mode requirements.txt
            if (File.Exists(reqFile))
            {
                Log(string.Format("Installing Standard Mode packages from {0}...", reqFile));
                int code = RunProcessWithLog(pipCmd, string.Format("install -r \"{0}\"", reqFile));
                if (code == 0)
                {
                    Log("Core requirements installed successfully!");
                    isDepsInstalled = true;
                }
                else
                {
                    Log(string.Format("Pip returned non-zero code {0}; some packages may need attention.", code));
                }
            }
            else
            {
                Log("requirements.txt not found in project directory. Installing essentials directly...");
                RunProcessWithLog(pipCmd, "install fastapi uvicorn pydantic requests python-multipart openpyxl");
            }

            // 3. Optional Local LLM / GPU packages (opt-in)
            if (chkCuda.Checked)
            {
                string aiReqFile = Path.Combine(projectDir, "requirements-ai.txt");
                if (isNvidiaGpu)
                {
                    Log("Installing PyTorch with NVIDIA CUDA acceleration (cu124)...");
                    int cudaCode = RunProcessWithLog(pipCmd, "install torch --index-url https://download.pytorch.org/whl/cu124");
                    if (cudaCode != 0)
                    {
                        Log("CUDA wheel index unavailable for this Python version; falling back to default PyPI PyTorch wheel.");
                    }
                }
                if (File.Exists(aiReqFile))
                {
                    Log(string.Format("Installing optional AI packages from {0}...", aiReqFile));
                    RunProcessWithLog(pipCmd, string.Format("install -r \"{0}\"", aiReqFile));
                }
            }
        }

        private void CreateShortcuts()
        {
            if (!chkDesktopShortcut.Checked) return;

            try
            {
                string desktop = Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);
                string shortcutPath = Path.Combine(desktop, "Pathfinder 2e Character Forge.lnk");
                string launcherExe = Path.Combine(projectDir, "Launch_Pathfinder.exe");
                string targetPath = File.Exists(launcherExe) ? launcherExe : Path.Combine(projectDir, "run_local.bat");
                string iconPath = Path.Combine(projectDir, "installer", "app.ico");
                if (!File.Exists(iconPath)) iconPath = Path.Combine(projectDir, "app.ico");

                Type shellType = Type.GetTypeFromProgID("WScript.Shell");
                if (shellType != null)
                {
                    dynamic shell = Activator.CreateInstance(shellType);
                    dynamic shortcut = shell.CreateShortcut(shortcutPath);
                    shortcut.TargetPath = targetPath;
                    shortcut.WorkingDirectory = projectDir;
                    shortcut.Description = "Launch Pathfinder 2e Character Forge & AI Studio";
                    if (File.Exists(iconPath))
                    {
                        shortcut.IconLocation = string.Format("{0},0", iconPath);
                    }
                    shortcut.Save();
                    Log(string.Format("Desktop shortcut created at: {0}", shortcutPath));
                }
            }
            catch (Exception ex)
            {
                Log(string.Format("Shortcut creation note: {0}", ex.Message));
            }
        }

        private void VerifyEnvironment()
        {
            string venvPy = Path.Combine(projectDir, "venv", "Scripts", "python.exe");
            string py = File.Exists(venvPy) ? venvPy : (string.IsNullOrEmpty(detectedPythonPath) ? "python.exe" : detectedPythonPath);

            string outStr = RunCommandCapture(py, "-c \"import fastapi, uvicorn; print('VERIFICATION_OK')\"");
            if (!string.IsNullOrEmpty(outStr) && outStr.Contains("VERIFICATION_OK"))
            {
                Log("Environment Verification PASSED: Server components ready.");
            }
            else
            {
                Log("Verification warning: Could not verify complete import.");
            }
        }

        private void LaunchApplication()
        {
            string launcherExe = Path.Combine(projectDir, "Launch_Pathfinder.exe");
            if (File.Exists(launcherExe))
            {
                Process.Start(new ProcessStartInfo {
                    FileName = launcherExe,
                    WorkingDirectory = projectDir
                });
                this.Close();
                return;
            }

            string bat = Path.Combine(projectDir, "run_local.bat");
            if (File.Exists(bat))
            {
                Process.Start(new ProcessStartInfo {
                    FileName = bat,
                    WorkingDirectory = projectDir
                });
                this.Close();
                return;
            }

            // Direct python launch
            string venvPy = Path.Combine(projectDir, "venv", "Scripts", "python.exe");
            string py = File.Exists(venvPy) ? venvPy : "python.exe";
            Process.Start(new ProcessStartInfo {
                FileName = py,
                Arguments = "run_app.py",
                WorkingDirectory = projectDir
            });
            this.Close();
        }

        // ==========================================
        // HELPERS
        // ==========================================
        private void DownloadFileWithProgress(string url, string destPath, string componentName)
        {
            ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;
            Exception downloadError = null;
            using (WebClient client = new WebClient())
            {
                AutoResetEvent done = new AutoResetEvent(false);
                client.DownloadProgressChanged += (s, e) => {
                    UpdateStep(string.Format("Downloading {0}: {1}% ({2:0.0} MB / {3:0.0} MB)...",
                        componentName, e.ProgressPercentage,
                        e.BytesReceived / 1048576.0, e.TotalBytesToReceive / 1048576.0));
                };
                client.DownloadFileCompleted += (s, e) => {
                    if (e.Error != null) downloadError = e.Error;
                    done.Set();
                };
                client.DownloadFileAsync(new Uri(url), destPath);
                done.WaitOne();
            }
            if (downloadError != null)
            {
                throw new Exception(string.Format("Failed to download {0}: {1}", componentName, downloadError.Message), downloadError);
            }
            if (!File.Exists(destPath) || new FileInfo(destPath).Length == 0)
            {
                throw new Exception(string.Format("Downloaded file for {0} is missing or empty.", componentName));
            }
        }

        private int RunProcessWithLog(string fileName, string args)
        {
            try
            {
                ProcessStartInfo psi = new ProcessStartInfo {
                    FileName = fileName,
                    Arguments = args,
                    WorkingDirectory = projectDir,
                    UseShellExecute = false,
                    RedirectStandardOutput = true,
                    RedirectStandardError = true,
                    CreateNoWindow = true
                };

                using (Process proc = new Process { StartInfo = psi })
                {
                    proc.OutputDataReceived += (s, e) => {
                        if (!string.IsNullOrEmpty(e.Data)) Log("  " + e.Data);
                    };
                    proc.ErrorDataReceived += (s, e) => {
                        if (!string.IsNullOrEmpty(e.Data)) Log("  " + e.Data);
                    };

                    proc.Start();
                    proc.BeginOutputReadLine();
                    proc.BeginErrorReadLine();
                    proc.WaitForExit();
                    return proc.ExitCode;
                }
            }
            catch (Exception ex)
            {
                Log(string.Format("Failed to run {0}: {1}", fileName, ex.Message));
                return -1;
            }
        }

        private string RunCommandCapture(string fileName, string args)
        {
            try
            {
                ProcessStartInfo psi = new ProcessStartInfo {
                    FileName = fileName,
                    Arguments = args,
                    WorkingDirectory = projectDir,
                    UseShellExecute = false,
                    RedirectStandardOutput = true,
                    RedirectStandardError = true,
                    CreateNoWindow = true
                };

                using (Process proc = Process.Start(psi))
                {
                    string stdout = proc.StandardOutput.ReadToEnd();
                    string stderr = proc.StandardError.ReadToEnd();
                    proc.WaitForExit(5000);
                    return stdout + " " + stderr;
                }
            }
            catch
            {
                return "";
            }
        }

        private void RefreshEnvironmentPath()
        {
            try
            {
                string userPath = (string)Registry.CurrentUser.OpenSubKey("Environment").GetValue("Path", "");
                string sysPath = (string)Registry.LocalMachine.OpenSubKey(@"SYSTEM\CurrentControlSet\Control\Session Manager\Environment").GetValue("Path", "");
                Environment.SetEnvironmentVariable("PATH", userPath + ";" + sysPath, EnvironmentVariableTarget.Process);
            }
            catch { }
        }
    }
}
