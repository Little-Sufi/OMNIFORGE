using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Net.Sockets;
using System.Threading;
using System.Windows.Forms;

namespace Omniforge.Desktop
{
    public class AppLauncher
    {
        private static Process _sidecarProcess;

        [STAThread]
        public static void Main(string[] args)
        {
            try
            {
                string projectRoot = FindProjectRoot();
                if (string.IsNullOrEmpty(projectRoot))
                {
                    MessageBox.Show(
                        "Could not locate the OMNIFORGE project directory.\nPlease ensure OMNIFORGE_Studio.exe is in the project folder or dist-desktop directory.",
                        "OMNIFORGE Studio - Error",
                        MessageBoxButtons.OK,
                        MessageBoxIcon.Error
                    );
                    return;
                }

                string pythonExe = FindPythonExecutable();
                if (string.IsNullOrEmpty(pythonExe))
                {
                    MessageBox.Show(
                        "Python 3.10+ was not detected on this machine.\nPlease install Python from https://www.python.org/ or ensure it is in your system PATH.",
                        "OMNIFORGE Studio - Prerequisite Missing",
                        MessageBoxButtons.OK,
                        MessageBoxIcon.Warning
                    );
                    return;
                }

                // Check if web server is already running on port 3000
                bool serverRunning = IsPortOpen("127.0.0.1", 3000);

                if (!serverRunning)
                {
                    // Launch background engine sidecar & static server
                    string launcherScript = Path.Combine(projectRoot, "apps", "desktop", "desktop_launcher.py");
                    if (File.Exists(launcherScript))
                    {
                        ProcessStartInfo psi = new ProcessStartInfo
                        {
                            FileName = pythonExe,
                            Arguments = "\"" + launcherScript + "\" --headless",
                            WorkingDirectory = projectRoot,
                            CreateNoWindow = true,
                            UseShellExecute = false,
                            WindowStyle = ProcessWindowStyle.Hidden
                        };

                        _sidecarProcess = Process.Start(psi);

                        // Wait for server to become available (up to 8 seconds)
                        for (int i = 0; i < 16; i++)
                        {
                            if (IsPortOpen("127.0.0.1", 3000)) break;
                            Thread.Sleep(500);
                        }
                    }
                }

                // Open Native Application Window (Chromium App Mode)
                string appUrl = "http://127.0.0.1:3000";
                string browserExe = FindBrowserAppModeExecutable();

                Process appWindowProcess = null;

                if (!string.IsNullOrEmpty(browserExe))
                {
                    ProcessStartInfo appPsi = new ProcessStartInfo
                    {
                        FileName = browserExe,
                        Arguments = "--app=" + appUrl + " --window-size=1550,950 --app-id=omniforge_studio",
                        UseShellExecute = false
                    };
                    appWindowProcess = Process.Start(appPsi);
                }
                else
                {
                    Process.Start(appUrl);
                }

                // If we spawned an app window process and a sidecar, wait for the app window to exit
                if (appWindowProcess != null && _sidecarProcess != null && !_sidecarProcess.HasExited)
                {
                    appWindowProcess.WaitForExit();
                    try
                    {
                        if (!_sidecarProcess.HasExited)
                        {
                            _sidecarProcess.Kill();
                        }
                    }
                    catch { }
                }
            }
            catch (Exception ex)
            {
                MessageBox.Show(
                    "Failed to launch OMNIFORGE Studio: " + ex.Message,
                    "OMNIFORGE Studio - Launch Error",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Error
                );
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

        private static string FindPythonExecutable()
        {
            // 1. Check PATH
            try
            {
                ProcessStartInfo psi = new ProcessStartInfo
                {
                    FileName = "python.exe",
                    Arguments = "--version",
                    CreateNoWindow = true,
                    UseShellExecute = false,
                    RedirectStandardOutput = true
                };
                using (Process p = Process.Start(psi))
                {
                    p.WaitForExit(1000);
                    if (p.ExitCode == 0) return "python.exe";
                }
            }
            catch { }

            // 2. Check PlatformIO penv
            string userProfile = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
            string penvPython = Path.Combine(userProfile, ".platformio", "penv", "Scripts", "python.exe");
            if (File.Exists(penvPython)) return penvPython;

            // 3. Check AppData local programs
            string localAppData = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string pyDir = Path.Combine(localAppData, "Programs", "Python");
            if (Directory.Exists(pyDir))
            {
                string[] subdirs = Directory.GetDirectories(pyDir, "Python*");
                if (subdirs.Length > 0)
                {
                    string cand = Path.Combine(subdirs[subdirs.Length - 1], "python.exe");
                    if (File.Exists(cand)) return cand;
                }
            }

            return null;
        }

        private static string FindBrowserAppModeExecutable()
        {
            string[] candidates = new string[]
            {
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86), @"Microsoft\Edge\Application\msedge.exe"),
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), @"Microsoft\Edge\Application\msedge.exe"),
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), @"Google\Chrome\Application\chrome.exe"),
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86), @"Google\Chrome\Application\chrome.exe"),
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), @"Google\Chrome\Application\chrome.exe"),
            };

            foreach (string path in candidates)
            {
                if (File.Exists(path)) return path;
            }
            return null;
        }

        private static bool IsPortOpen(string host, int port)
        {
            try
            {
                using (TcpClient client = new TcpClient())
                {
                    IAsyncResult result = client.BeginConnect(host, port, null, null);
                    bool success = result.AsyncWaitHandle.WaitOne(400);
                    if (!success) return false;
                    client.EndConnect(result);
                    return true;
                }
            }
            catch
            {
                return false;
            }
        }
    }
}
