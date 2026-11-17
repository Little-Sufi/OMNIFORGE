use serde::{Deserialize, Serialize};
use std::process::Command;
use std::sync::Mutex;
use tauri::{AppHandle, Manager, State};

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
}

#[tauri::command]
pub fn get_desktop_info(state: State<'_, DesktopState>) -> Result<DesktopInfo, String> {
    let token = state.sidecar_token.lock().unwrap().clone();
    let port = *state.sidecar_port.lock().unwrap();

    Ok(DesktopInfo {
        app_name: "OMNIFORGE".to_string(),
        version: "1.0.0".to_string(),
        os: std::env::consts::OS.to_string(),
        arch: std::env::consts::ARCH.to_string(),
        is_desktop: true,
        sidecar_port: port,
        sidecar_token: token,
    })
}

#[tauri::command]
pub async fn detect_local_ai() -> Result<LocalAiStatus, String> {
    let client = reqwest::Client::builder()
        .timeout(std::time::Duration::from_millis(1500))
        .build()
        .map_err(|e| e.to_string())?;

    // 1. Probe Ollama at http://127.0.0.1:11434/api/tags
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

    // 2. Probe LM Studio at http://127.0.0.1:1234/v1/models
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
pub fn send_notification(app: AppHandle, title: String, body: String) -> Result<(), String> {
    use tauri_plugin_notification::NotificationExt;
    app.notification()
        .builder()
        .title(title)
        .body(body)
        .show()
        .map_err(|e| e.to_string())
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let initial_token = uuid::Uuid::new_v4().to_string();
    let initial_port = 8000;

    let state = DesktopState {
        sidecar_token: Mutex::new(initial_token),
        sidecar_port: Mutex::new(initial_port),
    };

    tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        .plugin(tauri_plugin_fs::init())
        .plugin(tauri_plugin_dialog::init())
        .plugin(tauri_plugin_notification::init())
        .plugin(tauri_plugin_process::init())
        .manage(state)
        .invoke_handler(tauri::generate_handler![
            get_desktop_info,
            detect_local_ai,
            send_notification,
        ])
        .run(tauri::generate_context!())
        .expect("error while running OMNIFORGE Desktop Studio");
}
