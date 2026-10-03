using System;
using System.IO;
using System.Net;
using System.Drawing;
using System.Threading;
using System.Diagnostics;
using System.Windows.Forms;
using System.ComponentModel;

namespace PathfinderLauncher
{
    public class LauncherApp : ApplicationContext
    {
        private NotifyIcon trayIcon;
        private Process backendProcess;
        private string projectDir;
        private System.Windows.Forms.Timer pollTimer;
        private int pollAttempts = 0;
        private const int MAX_POLL_ATTEMPTS = 60; // 30 seconds at 500ms intervals

        [STAThread]
        public static void Main(string[] args)
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new LauncherApp());
        }

        public LauncherApp()
        {
            projectDir = AppDomain.CurrentDomain.BaseDirectory;
            if (!File.Exists(Path.Combine(projectDir, "run_app.py")))
            {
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

            InitializeTray();
            StartOrAttachServer();
        }

        private void InitializeTray()
        {
            ContextMenu contextMenu = new ContextMenu();
            contextMenu.MenuItems.Add(new MenuItem("⚔️ Pathfinder 2e Character Forge", (s, e) => OpenBrowser("http://localhost:8000")) { DefaultItem = true });
            contextMenu.MenuItems.Add(new MenuItem("-"));
            contextMenu.MenuItems.Add(new MenuItem("🌐 Open Web Studio", (s, e) => OpenBrowser("http://localhost:8000")));
            contextMenu.MenuItems.Add(new MenuItem("📖 Open API Documentation", (s, e) => OpenBrowser("http://localhost:8000/docs")));
            contextMenu.MenuItems.Add(new MenuItem("⚙️ Setup & Prerequisites Installer", (s, e) => LaunchSetup()));
            contextMenu.MenuItems.Add(new MenuItem("-"));
            contextMenu.MenuItems.Add(new MenuItem("❌ Stop Server & Exit", (s, e) => ExitApp()));

            trayIcon = new NotifyIcon();
            trayIcon.Text = "Pathfinder 2e Character Forge (Starting...)";
            trayIcon.ContextMenu = contextMenu;
            trayIcon.Visible = true;
            trayIcon.DoubleClick += (s, e) => OpenBrowser("http://localhost:8000");

            // Load icon
            string iconPath = Path.Combine(projectDir, "installer", "app.ico");
            if (!File.Exists(iconPath)) iconPath = Path.Combine(projectDir, "app.ico");
            if (File.Exists(iconPath))
            {
                try { trayIcon.Icon = new Icon(iconPath); } catch { trayIcon.Icon = SystemIcons.Application; }
            }
            else
            {
                trayIcon.Icon = SystemIcons.Application;
            }
        }

        private void StartOrAttachServer()
        {
            // First check if server is already running on port 8000
            if (IsServerAlive())
            {
                trayIcon.Text = "Pathfinder 2e (Active - http://localhost:8000)";
                trayIcon.ShowBalloonTip(3000, "Pathfinder 2e Active", "Connected to running server at http://localhost:8000", ToolTipIcon.Info);
                OpenBrowser("http://localhost:8000");
                return;
            }

            // Locate Python
            string venvPy = Path.Combine(projectDir, "venv", "Scripts", "python.exe");
            string pythonExe = "";

            if (File.Exists(venvPy))
            {
                pythonExe = venvPy;
            }
            else
            {
                // Check if system python is available
                try
                {
                    ProcessStartInfo psi = new ProcessStartInfo("python.exe", "--version") {
                        UseShellExecute = false,
                        CreateNoWindow = true
                    };
                    using (Process p = Process.Start(psi))
                    {
                        p.WaitForExit(2000);
                        if (p.ExitCode == 0) pythonExe = "python.exe";
                    }
                }
                catch { }
            }

            if (string.IsNullOrEmpty(pythonExe))
            {
                DialogResult dr = MessageBox.Show(
                    "Python / Virtual Environment was not found.\n\nWould you like to run the Setup & Prerequisites Installer now?",
                    "Pathfinder 2e - Setup Required",
                    MessageBoxButtons.YesNo,
                    MessageBoxIcon.Question);

                if (dr == DialogResult.Yes)
                {
                    LaunchSetup();
                }
                ExitApp();
                return;
            }

            // Launch run_app.py windowless
            try
            {
                ProcessStartInfo psi = new ProcessStartInfo {
                    FileName = pythonExe,
                    Arguments = "run_app.py",
                    WorkingDirectory = projectDir,
                    UseShellExecute = false,
                    CreateNoWindow = true
                };

                backendProcess = Process.Start(psi);
                trayIcon.ShowBalloonTip(4000, "Pathfinder 2e Character Forge", "Starting local AI engine & web server...", ToolTipIcon.Info);

                // Start polling until http://127.0.0.1:8000 is ready
                pollAttempts = 0;
                pollTimer = new System.Windows.Forms.Timer();
                pollTimer.Interval = 500;
                pollTimer.Tick += PollTimer_Tick;
                pollTimer.Start();
            }
            catch (Exception ex)
            {
                MessageBox.Show("Failed to launch Pathfinder server:\n" + ex.Message, "Launch Error", MessageBoxButtons.OK, MessageBoxIcon.Error);
                ExitApp();
            }
        }

        private void PollTimer_Tick(object sender, EventArgs e)
        {
            pollAttempts++;
            if (IsServerAlive())
            {
                pollTimer.Stop();
                pollTimer.Dispose();
                pollTimer = null;

                trayIcon.Text = "Pathfinder 2e (Active - http://localhost:8000)";
                trayIcon.ShowBalloonTip(3000, "Ready!", "Pathfinder 2e is ready. Opening web studio...", ToolTipIcon.Info);
                OpenBrowser("http://localhost:8000");
                return;
            }

            if (pollAttempts >= MAX_POLL_ATTEMPTS)
            {
                pollTimer.Stop();
                pollTimer.Dispose();
                pollTimer = null;

                // Server took too long or had an error
                trayIcon.Text = "Pathfinder 2e (Starting / Check Logs)";
                DialogResult res = MessageBox.Show(
                    "The server is taking longer than expected to start.\n\nWould you like to open the browser anyway?",
                    "Pathfinder 2e Launch Notice",
                    MessageBoxButtons.YesNo,
                    MessageBoxIcon.Information);

                if (res == DialogResult.Yes)
                {
                    OpenBrowser("http://localhost:8000");
                }
            }
        }

        private bool IsServerAlive()
        {
            try
            {
                HttpWebRequest req = (HttpWebRequest)WebRequest.Create("http://127.0.0.1:8000/api/model/status");
                req.Timeout = 800;
                req.Method = "GET";
                using (HttpWebResponse resp = (HttpWebResponse)req.GetResponse())
                {
                    return resp.StatusCode == HttpStatusCode.OK;
                }
            }
            catch
            {
                return false;
            }
        }

        private void OpenBrowser(string url)
        {
            try
            {
                Process.Start(new ProcessStartInfo {
                    FileName = url,
                    UseShellExecute = true
                });
            }
            catch (Exception ex)
            {
                MessageBox.Show("Could not open browser: " + ex.Message);
            }
        }

        private void LaunchSetup()
        {
            string setupExe = Path.Combine(projectDir, "Install_Prerequisites.exe");
            if (!File.Exists(setupExe)) setupExe = Path.Combine(projectDir, "Setup_Prerequisites.exe");
            if (!File.Exists(setupExe)) setupExe = Path.Combine(projectDir, "installer", "Setup_Prerequisites.exe");

            if (File.Exists(setupExe))
            {
                Process.Start(new ProcessStartInfo {
                    FileName = setupExe,
                    WorkingDirectory = projectDir
                });
            }
            else
            {
                MessageBox.Show("Setup executable not found at: " + setupExe);
            }
        }

        private void ExitApp()
        {
            if (pollTimer != null)
            {
                pollTimer.Stop();
                pollTimer.Dispose();
            }

            if (backendProcess != null && !backendProcess.HasExited)
            {
                try
                {
                    // Kill process tree
                    ProcessStartInfo psi = new ProcessStartInfo("taskkill", string.Format("/F /T /PID {0}", backendProcess.Id)) {
                        CreateNoWindow = true,
                        UseShellExecute = false
                    };
                    Process.Start(psi);
                }
                catch { }
            }

            if (trayIcon != null)
            {
                trayIcon.Visible = false;
                trayIcon.Dispose();
            }

            Application.Exit();
        }
    }
}
