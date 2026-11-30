use serde::{Deserialize, Serialize};
use std::process::{Child, Command};
use std::sync::Mutex;
use tauri::{AppHandle, Manager, RunEvent, State};
use tauri_plugin_dialog::DialogExt;
use tauri_plugin_shell::process::{CommandChild, CommandEvent};
use tauri_plugin_shell::ShellExt;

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

#[tauri::command]
fn get_desktop_info(state: State<'_, DesktopState>) -> Result<DesktopInfo, String> {
    let token = state.sidecar_token.lock().unwrap().clone();
    let port = *state.sidecar_port.lock().unwrap();

    Ok(DesktopInfo {
        app_name: "OMNIFORGE".to_string(),
        version: "1.0.2".to_string(),
        os: std::env::consts::OS.to_string(),
        arch: std::env::consts::ARCH.to_string(),
        is_desktop: true,
        sidecar_port: port,
        sidecar_token: token,
    })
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
        .manage(state)
        .setup(move |app| {
            spawn_sidecar(&app.handle().clone(), initial_port, &initial_token);
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            get_desktop_info,
            window_control,
            pick_workspace_folder,
            detect_local_ai,
            send_notification,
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
