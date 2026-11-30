import React from 'react'
import { X } from 'lucide-react'
import { FreeCloudHubView } from './FreeCloudHubView'

interface Props {
  isOpen: boolean
  onClose: () => void
}

export const FreeCloudHubModal: React.FC<Props> = ({ isOpen, onClose }) => {
  if (!isOpen) return null

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4">
      <div className="w-full max-w-5xl max-h-[88vh] overflow-y-auto rounded-2xl bg-[#090a0d] border border-[#1f2636] shadow-2xl p-5 relative">
        <button
          onClick={onClose}
          className="sticky top-0 float-right p-1.5 rounded-lg bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 text-zinc-400 hover:text-white z-10"
          aria-label="Close Free Cloud Models Hub"
        >
          <X className="w-4 h-4" />
        </button>
        <FreeCloudHubView onClose={onClose} />
      </div>
    </div>
  )
}
