import React from 'react'
import { TitleBar } from './components/layout/TitleBar'
import { ActivityBar } from './components/layout/ActivityBar'
import { StatusBar } from './components/layout/StatusBar'
import { WorkspaceLayout } from './components/workspace/WorkspaceLayout'
import { DashboardView } from './components/views/DashboardView'
import { ProjectsView } from './components/views/ProjectsView'
import { AgentsView } from './components/views/AgentsView'
import { AgentSwarmView } from './components/views/AgentSwarmView'
import { ModelsView } from './components/views/ModelsView'
import { MCPServersView } from './components/views/MCPServersView'
import { PluginsView } from './components/views/PluginsView'
import { ConnectorsView } from './components/views/ConnectorsView'
import { WorkflowsView } from './components/views/WorkflowsView'
import { TerminalView } from './components/views/TerminalView'
import { MemoryView } from './components/views/MemoryView'
import { AnalyticsView } from './components/views/AnalyticsView'
import { SettingsView } from './components/views/SettingsView'
import { BrowserResearchView } from './components/views/BrowserResearchView'
import { SecurityLabView } from './components/views/SecurityLabView'
import { useApp } from './context/AppContext'

const AppContent: React.FC = () => {
  const { activeNav } = useApp()

  const renderActiveView = () => {
    switch (activeNav) {
      case 'dashboard':
        return <DashboardView />
      case 'workspace':
        return <WorkspaceLayout />
      case 'projects':
        return <ProjectsView />
      case 'agents':
        return <AgentsView />
      case 'swarms':
        return <AgentSwarmView />
      case 'models':
        return <ModelsView />
      case 'mcp':
        return <MCPServersView />
      case 'plugins':
        return <PluginsView />
      case 'connectors':
        return <ConnectorsView />
      case 'workflows':
        return <WorkflowsView />
      case 'browser':
        return <BrowserResearchView />
      case 'terminal':
        return <TerminalView />
      case 'memory':
        return <MemoryView />
      case 'security':
        return <SecurityLabView />
      case 'analytics':
        return <AnalyticsView />
      case 'settings':
        return <SettingsView />
      default:
        return <WorkspaceLayout />
    }
  }

  return (
    <div className="w-screen h-screen flex flex-col bg-[#090a0d] text-zinc-100 overflow-hidden font-sans">
      {/* Native Desktop / Web Title Bar */}
      <TitleBar />

      {/* Main Middle Row (Activity Bar + Active View) */}
      <div className="flex-1 flex overflow-hidden">
        {/* 14-Item Vertical Navigation */}
        <ActivityBar />

        {/* Dynamic Route View with Smooth Transition */}
        <div key={activeNav} className="flex-1 flex flex-col overflow-hidden relative animate-view-enter">
          {renderActiveView()}
        </div>
      </div>

      {/* Persistent Status Bar */}
      <StatusBar />
    </div>
  )
}

export function App() {
  return <AppContent />
}

export default App
