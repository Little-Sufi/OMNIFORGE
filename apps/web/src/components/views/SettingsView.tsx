import React from 'react'
import { Settings, ShieldCheck, Key, Cpu, Moon, Terminal, Save } from 'lucide-react'

export const SettingsView: React.FC = () => {
  return (
    <div className="flex-1 h-full overflow-y-auto p-6 bg-[#090a0d] space-y-6 text-zinc-200">
      <div className="flex items-center justify-between border-b border-[#1f2430] pb-4">
        <div>
          <h1 className="text-xl font-bold text-zinc-100 flex items-center space-x-2">
            <Settings className="w-5 h-5 text-cyan-400" />
            <span>Platform Configuration & Security</span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Configure backend IPC, execution sandboxing, key encryption, and developer preferences.
          </p>
        </div>

        <button className="px-3 py-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs flex items-center space-x-1.5 shadow-glow-cyan">
          <Save className="w-3.5 h-3.5" />
          <span>Save Preferences</span>
        </button>
      </div>

      <div className="max-w-3xl space-y-6 text-xs">
        {/* Security & Sandbox Section */}
        <div className="p-4 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-3">
          <h2 className="font-semibold text-sm text-zinc-100 flex items-center space-x-2">
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
            <span>Execution Sandbox & Command Classification</span>
          </h2>
          <p className="text-zinc-400 text-xs">
            Controls which terminal actions run autonomously and which require manual developer grant.
          </p>

          <div className="space-y-2 pt-2">
            <label className="flex items-center justify-between p-2 rounded bg-zinc-900 border border-zinc-800">
              <div>
                <span className="font-medium text-zinc-200 block">Strict Path Jailing</span>
                <span className="text-[11px] text-zinc-500">Confine all file reads and writes strictly to workspace root</span>
              </div>
              <input type="checkbox" defaultChecked className="rounded bg-zinc-800 text-cyan-400" />
            </label>

            <label className="flex items-center justify-between p-2 rounded bg-zinc-900 border border-zinc-800">
              <div>
                <span className="font-medium text-zinc-200 block">Require Approval for Red-Tier Commands</span>
                <span className="text-[11px] text-zinc-500">Interactive prompt before executing rm, sudo, or destructive tools</span>
              </div>
              <input type="checkbox" defaultChecked className="rounded bg-zinc-800 text-cyan-400" />
            </label>
          </div>
        </div>

        {/* Backend IPC Section */}
        <div className="p-4 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-3">
          <h2 className="font-semibold text-sm text-zinc-100 flex items-center space-x-2">
            <Terminal className="w-4 h-4 text-cyan-400" />
            <span>FastAPI Backend IPC Gateway</span>
          </h2>

          <div className="space-y-2">
            <div>
              <label className="text-[11px] font-mono text-zinc-400 block mb-1">LOCAL ENDPOINT URL</label>
              <input
                type="text"
                defaultValue="http://127.0.0.1:8000"
                className="w-full p-2 rounded bg-zinc-900 border border-zinc-800 text-zinc-200 font-mono text-xs outline-none"
              />
            </div>
            <div>
              <label className="text-[11px] font-mono text-zinc-400 block mb-1">WEBSOCKET STREAM URL</label>
              <input
                type="text"
                defaultValue="ws://127.0.0.1:8000/api/v1/ws/stream"
                className="w-full p-2 rounded bg-zinc-900 border border-zinc-800 text-zinc-200 font-mono text-xs outline-none"
              />
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
