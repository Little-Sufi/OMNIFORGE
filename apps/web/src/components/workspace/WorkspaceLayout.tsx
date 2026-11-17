import React from 'react'
import { LeftPanel } from './LeftPanel'
import { CenterPanel } from './CenterPanel'
import { RightPanel } from './RightPanel'
import { BottomPanel } from './BottomPanel'
import { useApp } from '../../context/AppContext'

export const WorkspaceLayout: React.FC = () => {
  const { leftPanelOpen, rightPanelOpen, bottomPanelOpen } = useApp()

  return (
    <div className="flex-1 flex flex-col h-full overflow-hidden relative">
      {/* Top 3-Pane Row */}
      <div className="flex-1 flex overflow-hidden">
        {/* Left Panel */}
        {leftPanelOpen && <LeftPanel />}

        {/* Center Panel (Main Monaco Editor + Conversation) */}
        <CenterPanel />

        {/* Right Panel (Agent Activities & Task Telemetry) */}
        {rightPanelOpen && <RightPanel />}
      </div>

      {/* Bottom Panel (Integrated Terminal, Problems, Output, Tests) */}
      {bottomPanelOpen && <BottomPanel />}
    </div>
  )
}
