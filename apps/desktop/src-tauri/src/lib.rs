use serde::{Deserialize, Serialize};
use std::process::{Child, Command};
use std::sync::Mutex;
use tauri::{AppHandle, Emitter, Manager, RunEvent, State};
use tauri_plugin_dialog::DialogExt;
use tauri_plugin_shell::process::{CommandChild, CommandEvent};
use tauri_plugin_shell::ShellExt;
use tauri_plugin_updater::UpdaterExt;

#[derive(Debug, Serialize, Deserialize, Clone)]
pub struct DesktopInfo {
    pub app_name: String,
    pub version: String,
    pub os: String,
    pub arch: String,
    pub is_desktop: bool,
    pub sidecar_port: u16,
    pub sidecar_token: String,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct LocalAiStatus {
    pub ollama_detected: bool,
    pub ollama_models: Vec<String>,
    pub lm_studio_detected: bool,
    pub lm_studio_models: Vec<String>,
}

pub struct DesktopState {
    pub sidecar_token: Mutex<String>,
    pub sidecar_port: Mutex<u16>,
    pub sidecar_shell_child: Mutex<Option<CommandChild>>,
    pub sidecar_fallback_child: Mutex<Option<Child>>,
}

#[derive(Debug, Serialize, Deserialize, Clone)]
pub struct AppUpdateInfo {
    pub current_version: String,
    pub latest_version: String,
    pub update_available: bool,
    pub can_install_in_app: bool,
    pub release_url: String,
    pub release_notes: String,
    pub published_at: String,
}

#[derive(Debug, Deserialize)]
struct GitHubRelease {
    tag_name: Option<String>,
    html_url: Option<String>,
    body: Option<String>,
    published_at: Option<String>,
}

fn parse_semver_tuple(raw: &str) -> (u64, u64, u64) {
    let cleaned = raw.trim().trim_start_matches('v').split('-').next().unwrap_or("0.0.0");
    let mut parts = cleaned.split('.').filter_map(|p| p.parse::<u64>().ok());
    (
        parts.next().unwrap_or(0),
        parts.next().unwrap_or(0),
        parts.next().unwrap_or(0),
    )
}

fn is_newer_version(latest: &str, current: &str) -> bool {
    parse_semver_tuple(latest) > parse_semver_tuple(current)
}

async fn fetch_github_latest_release() -> Result<GitHubRelease, String> {
    let client = reqwest::Client::builder()
        .timeout(std::time::Duration::from_secs(10))
        .build()
        .map_err(|e| e.to_string())?;
    let resp = client
        .get("https://api.github.com/repos/Little-Sufi/OMNIFORGE/releases/latest")
        .header(
            reqwest::header::USER_AGENT,
            format!("OMNIFORGE-Desktop/{}", env!("CARGO_PKG_VERSION")),
        )
        .header(reqwest::header::ACCEPT, "application/vnd.github+json")
        .send()
        .await
        .map_err(|e| format!("GitHub release check failed: {e}"))?;

    if !resp.status().is_success() {
        return Err(format!("GitHub release API returned HTTP {}", resp.status()));
    }
    resp.json::<GitHubRelease>()
        .await
        .map_err(|e| format!("Invalid GitHub release payload: {e}"))
}

#[tauri::command]
fn get_desktop_info(state: State<'_, DesktopState>) -> Result<DesktopInfo, String> {
    let token = state.sidecar_token.lock().unwrap().clone();
    let port = *state.sidecar_port.lock().unwrap();

    Ok(DesktopInfo {
        app_name: "OMNIFORGE".to_string(),
        version: env!("CARGO_PKG_VERSION").to_string(),
        os: std::env::consts::OS.to_string(),
        arch: std::env::consts::ARCH.to_string(),
        is_desktop: true,
        sidecar_port: port,
        sidecar_token: token,
    })
}

#[tauri::command]
async fn check_app_update(app: AppHandle) -> Result<AppUpdateInfo, String> {
    let current_version = env!("CARGO_PKG_VERSION").to_string();
    let default_release_url = "https://github.com/Little-Sufi/OMNIFORGE/releases/latest".to_string();

    if let Ok(updater) = app.updater() {
        if let Ok(Some(update)) = updater.check().await {
            return Ok(AppUpdateInfo {
                current_version,
                latest_version: update.version,
                update_available: true,
                can_install_in_app: true,
                release_url: default_release_url,
                release_notes: update.body.unwrap_or_default(),
                published_at: update.date.map(|d| d.to_string()).unwrap_or_default(),
            });
        }
    }

    let gh = fetch_github_latest_release().await?;
    let raw_tag = gh.tag_name.unwrap_or_else(|| current_version.clone());
    let latest_clean = raw_tag.trim().trim_start_matches('v').to_string();
    let update_available = is_newer_version(&latest_clean, &current_version);

    Ok(AppUpdateInfo {
        current_version,
        latest_version: latest_clean,
        update_available,
        can_install_in_app: false,
        release_url: gh.html_url.unwrap_or(default_release_url),
        release_notes: gh.body.unwrap_or_default(),
        published_at: gh.published_at.unwrap_or_default(),
    })
}

#[tauri::command]
async fn install_app_update(app: AppHandle) -> Result<String, String> {
    let updater = app.updater().map_err(|e| {
        format!(
            "Signed in-app updater is not configured in this build ({e}). Download the latest release from https://github.com/Little-Sufi/OMNIFORGE/releases/latest"
        )
    })?;

    match updater.check().await.map_err(|e| e.to_string())? {
        Some(update) => {
            update
                .download_and_install(|_, _| {}, || {})
                .await
                .map_err(|e| format!("Failed to download/install update: {e}"))?;
            app.restart();
        }
        None => Ok("OMNIFORGE Desktop is already up to date.".to_string()),
    }
}

#[tauri::command]
fn window_control(window: tauri::WebviewWindow, action: String) -> Result<(), String> {
    match action.as_str() {
        "minimize" => window.minimize().map_err(|e| e.to_string()),
        "maximize" => {
            let is_max = window.is_maximized().unwrap_or(false);
            if is_max {
                window.unmaximize().map_err(|e| e.to_string())
            } else {
                window.maximize().map_err(|e| e.to_string())
            }
        }
        "close" => window.close().map_err(|e| e.to_string()),
        "drag" => window.start_dragging().map_err(|e| e.to_string()),
        _ => Ok(()),
    }
}

#[tauri::command]
async fn pick_workspace_folder(app: AppHandle) -> Result<Option<String>, String> {
    let folder = app
        .dialog()
        .file()
        .set_title("Open Project Workspace Folder")
        .blocking_pick_folder();

    match folder {
        Some(path) => {
            let p = path.into_path().map_err(|e| e.to_string())?;
            Ok(Some(p.to_string_lossy().into_owned()))
        }
        None => Ok(None),
    }
}

#[tauri::command]
async fn detect_local_ai() -> Result<LocalAiStatus, String> {
    let client = reqwest::Client::builder()
        .timeout(std::time::Duration::from_millis(1500))
        .build()
        .map_err(|e| e.to_string())?;

    let mut ollama_detected = false;
    let mut ollama_models = Vec::new();
    if let Ok(res) = client.get("http://127.0.0.1:11434/api/tags").send().await {
        if res.status().is_success() {
            ollama_detected = true;
            if let Ok(json) = res.json::<serde_json::Value>().await {
                if let Some(models) = json.get("models").and_then(|m| m.as_array()) {
                    for m in models {
                        if let Some(name) = m.get("name").and_then(|n| n.as_str()) {
                            ollama_models.push(name.to_string());
                        }
                    }
                }
            }
        }
    }

    let mut lm_studio_detected = false;
    let mut lm_studio_models = Vec::new();
    if let Ok(res) = client.get("http://127.0.0.1:1234/v1/models").send().await {
        if res.status().is_success() {
            lm_studio_detected = true;
            if let Ok(json) = res.json::<serde_json::Value>().await {
                if let Some(data) = json.get("data").and_then(|d| d.as_array()) {
                    for m in data {
                        if let Some(id) = m.get("id").and_then(|i| i.as_str()) {
                            lm_studio_models.push(id.to_string());
                        }
                    }
                }
            }
        }
    }

    Ok(LocalAiStatus {
        ollama_detected,
        ollama_models,
        lm_studio_detected,
        lm_studio_models,
    })
}

#[tauri::command]
fn send_notification(app: AppHandle, title: String, body: String) -> Result<(), String> {
    use tauri_plugin_notification::NotificationExt;
    app.notification()
        .builder()
        .title(title)
        .body(body)
        .show()
        .map_err(|e| e.to_string())
}

fn resolve_initial_workspace() -> String {
    if let Ok(cwd) = std::env::current_dir() {
        let lower = cwd.to_string_lossy().to_lowercase();
        let is_system_dir = lower.contains("\\windows\\system32")
            || lower.contains("\\appdata\\local\\omniforge")
            || lower.contains("\\program files")
            || lower == "/"
            || lower.starts_with("/usr/");
        if !is_system_dir {
            return cwd.to_string_lossy().into_owned();
        }
    }
    dirs::home_dir()
        .unwrap_or_else(|| std::path::PathBuf::from("."))
        .to_string_lossy()
        .into_owned()
}

fn spawn_sidecar(app: &AppHandle, port: u16, token: &str) {
    let port_str = port.to_string();
    let workspace_dir = resolve_initial_workspace();

    // 1. Primary path: Bundled PyInstaller native sidecar (`externalBin`)
    if let Ok(sidecar_cmd) = app.shell().sidecar("omniforge-sidecar") {
        if let Ok((mut rx, child)) = sidecar_cmd
            .args([
                "--port",
                &port_str,
                "--token",
                token,
                "--workspace",
                &workspace_dir,
            ])
            .spawn()
        {
            if let Some(state) = app.try_state::<DesktopState>() {
                *state.sidecar_shell_child.lock().unwrap() = Some(child);
            }
            tauri::async_runtime::spawn(async move {
                while let Some(event) = rx.recv().await {
                    if let CommandEvent::Terminated(_) = event {
                        break;
                    }
                }
            });
            return;
        }
    }

    // 2. Development fallback: host Python interpreter
    let python_cmd = if cfg!(target_os = "windows") { "python" } else { "python3" };
    if let Ok(child) = Command::new(python_cmd)
        .args([
            "-m",
            "omniforge_engine.desktop.sidecar",
            "--port",
            &port_str,
            "--token",
            token,
            "--workspace",
            &workspace_dir,
        ])
        .spawn()
    {
        if let Some(state) = app.try_state::<DesktopState>() {
            *state.sidecar_fallback_child.lock().unwrap() = Some(child);
        }
    }
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let initial_token = uuid::Uuid::new_v4().to_string();
    let initial_port: u16 = 8484;

    let state = DesktopState {
        sidecar_token: Mutex::new(initial_token.clone()),
        sidecar_port: Mutex::new(initial_port),
        sidecar_shell_child: Mutex::new(None),
        sidecar_fallback_child: Mutex::new(None),
    };

    let app = tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        .plugin(tauri_plugin_fs::init())
        .plugin(tauri_plugin_dialog::init())
        .plugin(tauri_plugin_notification::init())
        .plugin(tauri_plugin_process::init())
        .plugin(tauri_plugin_updater::Builder::new().build())
        .manage(state)
        .setup(move |app| {
            let handle = app.handle().clone();
            spawn_sidecar(&handle, initial_port, &initial_token);
            let update_handle = app.handle().clone();
            tauri::async_runtime::spawn(async move {
                tokio::time::sleep(std::time::Duration::from_secs(4)).await;
                if let Ok(info) = check_app_update(update_handle.clone()).await {
                    if info.update_available {
                        let _ = update_handle.emit("omniforge://update-available", info);
                    }
                }
            });
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            get_desktop_info,
            window_control,
            pick_workspace_folder,
            detect_local_ai,
            send_notification,
            check_app_update,
            install_app_update,
        ])
        .build(tauri::generate_context!())
        .expect("error while building OMNIFORGE Desktop Studio");

    app.run(|app_handle, event| {
        if let RunEvent::Exit = event {
            if let Some(state) = app_handle.try_state::<DesktopState>() {
                if let Some(child) = state.sidecar_shell_child.lock().unwrap().take() {
                    let _ = child.kill();
                }
                if let Some(mut child) = state.sidecar_fallback_child.lock().unwrap().take() {
                    let _ = child.kill();
                }
            }
        }
    });
}
