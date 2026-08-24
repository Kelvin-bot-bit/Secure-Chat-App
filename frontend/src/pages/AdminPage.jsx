import { useState } from 'react'
import { Link } from 'react-router-dom'
import AdminOverview from '../components/admin/AdminOverview.jsx'
import AdminUsers from '../components/admin/AdminUsers.jsx'
import AdminAuditLogs from '../components/admin/AdminAuditLogs.jsx'
import AdminSystemStatus from '../components/admin/AdminSystemStatus.jsx'

const TABS = [
  { key: 'overview', label: 'Overview' },
  { key: 'users', label: 'Users' },
  { key: 'audit', label: 'Audit logs' },
  { key: 'system', label: 'System' },
]

export default function AdminPage() {
  const [tab, setTab] = useState('overview')

  return (
    <div className="flex h-screen w-screen flex-col overflow-hidden bg-ink">
      <header className="flex items-center gap-4 border-b border-line px-4 py-3 sm:px-6">
        <Link to="/" className="text-muted hover:text-paper" aria-label="Back to chat">
          <BackIcon />
        </Link>
        <div>
          <p className="font-display text-lg font-semibold text-paper">Admin</p>
          <p className="text-xs text-muted">Users, activity, and system health</p>
        </div>
      </header>

      <nav className="flex gap-1 border-b border-line px-4 py-2 sm:px-6">
        {TABS.map((t) => (
          <button
            key={t.key}
            onClick={() => setTab(t.key)}
            className={`rounded-lg px-3 py-1.5 text-sm font-medium transition-colors
              ${tab === t.key ? 'bg-surface-hi text-paper' : 'text-muted hover:text-paper'}`}
          >
            {t.label}
          </button>
        ))}
      </nav>

      <div className="flex-1 overflow-y-auto p-4 sm:p-6">
        {tab === 'overview' && <AdminOverview />}
        {tab === 'users' && <AdminUsers />}
        {tab === 'audit' && <AdminAuditLogs />}
        {tab === 'system' && <AdminSystemStatus />}
      </div>
    </div>
  )
}

function BackIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="m15 18-6-6 6-6" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}
