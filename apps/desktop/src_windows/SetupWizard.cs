using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Windows.Forms;

namespace Omniforge.Setup
{
    public class SetupWizard : Form
    {
        private CheckBox _chkDesktop;
        private CheckBox _chkStartMenu;
        private CheckBox _chkLaunch;
        private Button _btnInstall;
        private Label _lblStatus;
        private ProgressBar _progBar;

        public SetupWizard()
        {
            InitializeComponents();
        }

        private void InitializeComponents()
        {
            this.Text = "OMNIFORGE Studio v1.0.0 Setup Wizard";
            this.Size = new Size(580, 440);
            this.StartPosition = FormStartPosition.CenterScreen;
            this.FormBorderStyle = FormBorderStyle.FixedDialog;
            this.MaximizeBox = false;
            this.BackColor = Color.FromArgb(16, 20, 29);
            this.ForeColor = Color.White;
            this.Font = new Font("Segoe UI", 9.5f, FontStyle.Regular);

            // Header Banner
            Panel header = new Panel
            {
                Dock = DockStyle.Top,
                Height = 85,
                BackColor = Color.FromArgb(11, 13, 19)
            };

            Label title = new Label
            {
                Text = "OMNIFORGE STUDIO v1.0.0",
                Font = new Font("Segoe UI", 15f, FontStyle.Bold),
                ForeColor = Color.FromArgb(0, 240, 255),
                Location = new Point(24, 16),
                AutoSize = true
            };

            Label subtitle = new Label
            {
                Text = "Autonomous AI Software Engineering Platform — Windows Desktop Installer",
                Font = new Font("Segoe UI", 8.5f, FontStyle.Regular),
                ForeColor = Color.FromArgb(160, 174, 192),
                Location = new Point(25, 48),
                AutoSize = true
            };

            header.Controls.Add(title);
            header.Controls.Add(subtitle);
            this.Controls.Add(header);

            // Information Box
            Label desc = new Label
            {
                Text = "This setup wizard will configure OMNIFORGE Studio on your computer.\n\n" +
                       "Included Subsystems:\n" +
                       "  • 12 Autonomous Swarm Agent Archetypes & Topologies\n" +
                       "  • Universal Free AI Model Discovery Engine & Capability Profiles\n" +
                       "  • OMNIFORGE Security Lab (12 Tools, Sandboxes & Reporting)\n" +
                       "  • Native Operating System Terminal & Loopback Sidecar (127.0.0.1:8484)",
                Location = new Point(28, 100),
                Size = new Size(520, 120),
                ForeColor = Color.FromArgb(226, 232, 240)
            };
            this.Controls.Add(desc);

            // Checkboxes
            _chkDesktop = new CheckBox
            {
                Text = "Create a Desktop shortcut",
                Checked = true,
                Location = new Point(32, 230),
                AutoSize = true,
                ForeColor = Color.White
            };
            this.Controls.Add(_chkDesktop);

            _chkStartMenu = new CheckBox
            {
                Text = "Create a Start Menu shortcut",
                Checked = true,
                Location = new Point(32, 258),
                AutoSize = true,
                ForeColor = Color.White
            };
            this.Controls.Add(_chkStartMenu);

            _chkLaunch = new CheckBox
            {
                Text = "Launch OMNIFORGE Studio after installation completes",
                Checked = true,
                Location = new Point(32, 286),
                AutoSize = true,
                ForeColor = Color.White
            };
            this.Controls.Add(_chkLaunch);

            // Progress Bar
            _progBar = new ProgressBar
            {
                Location = new Point(30, 320),
                Size = new Size(505, 14),
                Visible = false
            };
            this.Controls.Add(_progBar);

            _lblStatus = new Label
            {
                Text = "Ready to install.",
                Location = new Point(30, 342),
                Size = new Size(350, 20),
                ForeColor = Color.FromArgb(160, 174, 192)
            };
            this.Controls.Add(_lblStatus);

            // Buttons
            _btnInstall = new Button
            {
                Text = "Install Now",
                Location = new Point(415, 345),
                Size = new Size(120, 36),
                BackColor = Color.FromArgb(0, 240, 255),
                ForeColor = Color.Black,
                FlatStyle = FlatStyle.Flat,
                Font = new Font("Segoe UI", 10f, FontStyle.Bold),
                Cursor = Cursors.Hand
            };
            _btnInstall.FlatAppearance.BorderSize = 0;
            _btnInstall.Click += BtnInstall_Click;
            this.Controls.Add(_btnInstall);
        }

        private void BtnInstall_Click(object sender, EventArgs e)
        {
            _btnInstall.Enabled = false;
            _progBar.Visible = true;
            _progBar.Value = 20;
            _lblStatus.Text = "Configuring application environment...";

            try
            {
                string projectRoot = FindProjectRoot();
                if (string.IsNullOrEmpty(projectRoot))
                {
                    MessageBox.Show("Could not find OMNIFORGE project root directory.", "Setup Error", MessageBoxButtons.OK, MessageBoxIcon.Error);
                    _btnInstall.Enabled = true;
                    return;
                }

                _progBar.Value = 50;
                string exePath = Path.Combine(projectRoot, "dist-desktop", "windows", "OMNIFORGE_Studio.exe");
                if (!File.Exists(exePath))
                {
                    // Fallback to launcher bat
                    exePath = Path.Combine(projectRoot, "dist-desktop", "windows", "OMNIFORGE_Studio.bat");
                }

                _lblStatus.Text = "Creating shortcuts...";
                Type shellType = Type.GetTypeFromProgID("WScript.Shell");
                dynamic shell = Activator.CreateInstance(shellType);

                // Start Menu
                if (_chkStartMenu.Checked)
                {
                    string startMenu = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), @"Microsoft\Windows\Start Menu\Programs\OMNIFORGE");
                    if (!Directory.Exists(startMenu)) Directory.CreateDirectory(startMenu);
                    dynamic shortcut = shell.CreateShortcut(Path.Combine(startMenu, "OMNIFORGE Studio.lnk"));
                    shortcut.TargetPath = exePath;
                    shortcut.WorkingDirectory = projectRoot;
                    shortcut.Description = "OMNIFORGE Studio - Autonomous AI Engineering Platform";
                    shortcut.Save();
                }

                _progBar.Value = 80;

                // Desktop
                if (_chkDesktop.Checked)
                {
                    string desktop = Environment.GetFolderPath(Environment.SpecialFolder.Desktop);
                    dynamic shortcut = shell.CreateShortcut(Path.Combine(desktop, "OMNIFORGE Studio.lnk"));
                    shortcut.TargetPath = exePath;
                    shortcut.WorkingDirectory = projectRoot;
                    shortcut.Description = "OMNIFORGE Studio";
                    shortcut.Save();
                }

                _progBar.Value = 100;
                _lblStatus.Text = "Installation completed successfully!";

                MessageBox.Show(
                    "OMNIFORGE Studio has been successfully installed!\nShortcuts have been created.",
                    "Setup Complete",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Information
                );

                if (_chkLaunch.Checked)
                {
                    Process.Start(new ProcessStartInfo
                    {
                        FileName = exePath,
                        WorkingDirectory = projectRoot
                    });
                }

                this.Close();
            }
            catch (Exception ex)
            {
                MessageBox.Show("Installation error: " + ex.Message, "Error", MessageBoxButtons.OK, MessageBoxIcon.Error);
                _btnInstall.Enabled = true;
            }
        }

        private static string FindProjectRoot()
        {
            string current = AppDomain.CurrentDomain.BaseDirectory;
            for (int i = 0; i < 5; i++)
            {
                if (File.Exists(Path.Combine(current, "apps", "desktop", "desktop_launcher.py")))
                {
                    return current;
                }
                DirectoryInfo parent = Directory.GetParent(current);
                if (parent == null) break;
                current = parent.FullName;
            }
            return null;
        }

        [STAThread]
        public static void Main()
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new SetupWizard());
        }
    }
}
