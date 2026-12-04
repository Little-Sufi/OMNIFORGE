# OMNIFORGE Desktop Studio — Installation & Operations Guide

OMNIFORGE is distributed as a native desktop application powered by **Tauri 2** with an internal authenticated sidecar architecture.

---

## 1. System Requirements

### Windows
- **Operating System:** Windows 10 (Version 2004 / Build 19041 or higher) or Windows 11 (64-bit).
- **Runtimes:** Microsoft Edge WebView2 (preinstalled on Windows 10/11).
- **RAM:** 4 GB minimum (8 GB recommended for local swarms).
- **Disk Space:** ~250 MB for the base desktop studio.

### Linux
- **Distributions:** Debian 11+, Ubuntu 20.04+, Kali Linux 2023+, Fedora 38+, Arch Linux.
- **Dependencies:**
  - Debian / Ubuntu / Kali: `sudo apt install libwebkit2gtk-4.1-0 libgtk-3-0 libayatana-appindicator3-1`
  - Fedora / RHEL: `sudo dnf install webkit2gtk4.1 gtk3 libappindicator-gtk3`
  - Arch Linux: `sudo pacman -S webkit2gtk-4.1 gtk3 libappindicator-gtk3`
- **RAM:** 4 GB minimum (8 GB recommended).

---

## 2. Windows Installation

### Option A: Standard Setup (NSIS Executable)
1. Download `OMNIFORGE_Studio_v1.0.0_Setup.exe`.
2. Double-click the installer.
3. Choose your destination directory (defaults to `%LOCALAPPDATA%\OMNIFORGE`).
4. Select whether to create a Desktop shortcut and Start Menu entry.
5. Click **Install**.
6. Launch **OMNIFORGE Studio** from the Start Menu or Desktop shortcut.

### Option B: Enterprise MSI Installer
For enterprise deployment or silent installation via Group Policy / Intune:
```powershell
msiexec /i OMNIFORGE_Studio_v1.0.0_x64_en-US.msi /quiet /qn /norestart
```

### Uninstallation on Windows
- Open **Windows Settings** -> **Apps** -> **Installed Apps**.
- Search for `OMNIFORGE Studio` and click **Uninstall**.
- Alternatively, run `%LOCALAPPDATA%\OMNIFORGE\uninst.exe`.

---

## 3. Linux Installation

### Option A: Universal AppImage
The AppImage runs out-of-the-box on all modern Linux distributions without requiring root privileges:
```bash
chmod +x OMNIFORGE-1.0.0-x86_64.AppImage
./OMNIFORGE-1.0.0-x86_64.AppImage
```

### Option B: Debian / Ubuntu / Kali (.deb)
```bash
sudo dpkg -i omniforge_1.0.0_amd64.deb
sudo apt install -f  # Fix missing dependencies if required
```

### Option C: Fedora / Red Hat (.rpm)
```bash
sudo rpm -i omniforge-1.0.0.x86_64.rpm
# or with DNF:
sudo dnf install ./omniforge-1.0.0.x86_64.rpm
```

### Option D: Flatpak
```bash
flatpak install dev.omniforge.desktop.flatpak
flatpak run dev.omniforge.desktop
```

### Uninstallation on Linux
- **Debian / Ubuntu:** `sudo apt remove omniforge`
- **Fedora / RHEL:** `sudo dnf remove omniforge`
- **Flatpak:** `flatpak uninstall dev.omniforge.desktop`

---

## 4. Local AI Integration (Ollama & LM Studio)

OMNIFORGE does **not** bundle gigabytes of heavy model weights into the desktop installer. Instead, it seamlessly connects to your locally installed model runners:

### Setting Up Ollama
1. Download Ollama from [ollama.com](https://ollama.com).
2. Start Ollama and download any free open-weight model:
   ```bash
   ollama pull qwen2.5-coder:7b
   ollama pull llama3.2:3b
   ```
3. OMNIFORGE automatically detects the local Ollama instance at `http://127.0.0.1:11434` and lists all pulled models in the Models tab.

### Setting Up LM Studio
1. Download LM Studio from [lmstudio.ai](https://lmstudio.ai).
2. Download any GGUF model (e.g. DeepSeek-R1-Distill, Qwen2.5-Coder).
3. Switch to the **Local Server** tab in LM Studio and click **Start Server** (defaults to `http://127.0.0.1:1234`).
4. OMNIFORGE automatically detects the server and maps the model into the Universal Router.

---

## 5. Security & Sidecar Architecture

- **Authenticated Loopback Only:** The desktop backend binds strictly to `127.0.0.1` and generates a one-time dynamic token per session (`X-Omniforge-Token`). No unauthenticated local or network access is permitted.
- **5-Tier Permission Policy:** Every file edit, deletion, command execution, and system modification is verified against the selected permission level. Critical system directories (`C:\Windows`, `/etc`, `/usr`, `/root`) are strictly protected.
- **Headless Server Mode:** To run OMNIFORGE as a headless backend on a dedicated server:
  ```bash
  python -m omniforge_engine.desktop.sidecar --headless --port 8484 --token "my-custom-secure-token"
  ```
