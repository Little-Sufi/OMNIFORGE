import React from 'react'
import {
  LayoutDashboard,
  Code2,
  FolderGit2,
  Bot,
  Network,
  Cpu,
  Server,
  Puzzle,
  Cable,
  GitMerge,
  Globe,
  Terminal,
  ShieldAlert,
  Database,
  BarChart3,
  Settings
} from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { NavItem } from '../../types'

interface NavButtonProps {
  id: NavItem
  label: string
  icon: React.ReactNode
  badge?: string | number
  badgeColor?: 'cyan' | 'emerald' | 'amber' | 'crimson'
  active: boolean
  onClick: () => void
}

const NavButton: React.FC<NavButtonProps> = ({
  label,
  icon,
  badge,
  badgeColor = 'cyan',
  active,
  onClick
}) => {
  const badgeClasses = {
    cyan: 'bg-cyan-500 text-black',
    emerald: 'bg-emerald-500 text-black',
    amber: 'bg-amber-500 text-black',
    crimson: 'bg-crimson-500 text-white'
  }

  return (
    <div className="relative group w-full flex justify-center py-0.5">
      <button
        onClick={onClick}
        className={`w-9 h-9 rounded-lg flex items-center justify-center transition-all duration-200 relative ${
          active
            ? 'bg-zinc-800/80 text-cyan-400 border border-cyan-500/30 shadow-glow-cyan'
            : 'text-zinc-500 hover:text-zinc-200 hover:bg-zinc-900/60'
        }`}
        aria-label={label}
      >
        {icon}
        {badge && (
          <span
            className={`absolute top-0.5 right-0.5 min-w-3.5 h-3.5 px-0.5 rounded-full text-[8px] font-bold flex items-center justify-center ${badgeClasses[badgeColor]}`}
          >
            {badge}
          </span>
        )}
      </button>

      {/* Hover Tooltip */}
      <div className="absolute left-14 top-1/2 -translate-y-1/2 bg-[#161820] text-zinc-100 text-xs font-medium px-2.5 py-1 rounded border border-[#272d3b] shadow-panel whitespace-nowrap opacity-0 group-hover:opacity-100 transition-opacity pointer-events-none z-50">
        <span>{label}</span>
      </div>
    </div>
  )
}

export const ActivityBar: React.FC = () => {
  const { activeNav, setActiveNav, mcpServers, plugins } = useApp()

  const connectedMCPCount = mcpServers.filter(s => s.status === 'connected').length
  const enabledPluginsCount = plugins.filter(p => p.isEnabled).length

  return (
    <nav className="w-14 bg-[#0a0b0f] border-r border-[#1f2430] flex flex-col justify-between items-center py-1.5 select-none z-20 overflow-y-auto overflow-x-hidden">
      {/* Complete 16-View Agentic Engineering Navigation (100% Backend-Wired) */}
      <div className="w-full flex flex-col items-center space-y-0.5">
        <NavButton
          id="dashboard"
          label="Mission Control"
          icon={<LayoutDashboard className="w-4 h-4" />}
          active={activeNav === 'dashboard'}
          onClick={() => setActiveNav('dashboard')}
        />
        <NavButton
          id="workspace"
          label="Agent IDE & Chat"
          icon={<Code2 className="w-4 h-4" />}
          active={activeNav === 'workspace'}
          onClick={() => setActiveNav('workspace')}
        />
        <NavButton
          id="projects"
          label="Projects & Rules"
          icon={<FolderGit2 className="w-4 h-4" />}
          active={activeNav === 'projects'}
          onClick={() => setActiveNav('projects')}
        />

        <div className="w-6 h-[1px] bg-zinc-800/80 my-1" />

        <NavButton
          id="agents"
          label="Agents & Roles"
          icon={<Bot className="w-4 h-4" />}
          active={activeNav === 'agents'}
          onClick={() => setActiveNav('agents')}
        />
        <NavButton
          id="swarms"
          label="Agent Swarm"
          icon={<Network className="w-4 h-4" />}
          active={activeNav === 'swarms'}
          onClick={() => setActiveNav('swarms')}
        />
        <NavButton
          id="models"
          label="AI Providers & Models"
          icon={<Cpu className="w-4 h-4" />}
          active={activeNav === 'models'}
          onClick={() => setActiveNav('models')}
        />
        <NavButton
          id="mcp"
          label="MCP Integrations"
          icon={<Server className="w-4 h-4" />}
          badge={connectedMCPCount > 0 ? connectedMCPCount : undefined}
          badgeColor="cyan"
          active={activeNav === 'mcp'}
          onClick={() => setActiveNav('mcp')}
        />
        <NavButton
          id="plugins"
          label="Plugins & Skills"
          icon={<Puzzle className="w-4 h-4" />}
          badge={enabledPluginsCount > 0 ? enabledPluginsCount : undefined}
          badgeColor="emerald"
          active={activeNav === 'plugins'}
          onClick={() => setActiveNav('plugins')}
        />
        <NavButton
          id="connectors"
          label="System Connectors"
          icon={<Cable className="w-4 h-4" />}
          active={activeNav === 'connectors'}
          onClick={() => setActiveNav('connectors')}
        />
        <NavButton
          id="workflows"
          label="Workflow Pipelines"
          icon={<GitMerge className="w-4 h-4" />}
          active={activeNav === 'workflows'}
          onClick={() => setActiveNav('workflows')}
        />

        <div className="w-6 h-[1px] bg-zinc-800/80 my-1" />

        <NavButton
          id="browser"
          label="Browser & Web Fetch"
          icon={<Globe className="w-4 h-4" />}
          active={activeNav === 'browser'}
          onClick={() => setActiveNav('browser')}
        />
        <NavButton
          id="terminal"
          label="Device Terminal"
          icon={<Terminal className="w-4 h-4" />}
          active={activeNav === 'terminal'}
          onClick={() => setActiveNav('terminal')}
        />
        <NavButton
          id="security"
          label="CyberSec & VPN Ops"
          icon={<ShieldAlert className="w-4 h-4 text-cyan-400" />}
          badge="OPS"
          badgeColor="cyan"
          active={activeNav === 'security'}
          onClick={() => setActiveNav('security')}
        />
        <NavButton
          id="memory"
          label="Workspace Memory"
          icon={<Database className="w-4 h-4" />}
          active={activeNav === 'memory'}
          onClick={() => setActiveNav('memory')}
        />
        <NavButton
          id="analytics"
          label="Telemetry & Analytics"
          icon={<BarChart3 className="w-4 h-4" />}
          active={activeNav === 'analytics'}
          onClick={() => setActiveNav('analytics')}
        />
      </div>

      {/* Bottom Settings */}
      <div className="w-full flex flex-col items-center pt-1">
        <NavButton
          id="settings"
          label="Settings & Typography"
          icon={<Settings className="w-4 h-4" />}
          active={activeNav === 'settings'}
          onClick={() => setActiveNav('settings')}
        />
      </div>
    </nav>
  )
}
