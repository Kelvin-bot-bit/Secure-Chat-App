import { useEffect, useState } from 'react'
import { api, extractErrorMessage } from '../../lib/api'
import { useToast } from '../../context/ToastContext.jsx'
import Spinner from '../common/Spinner.jsx'
import { formatRelative } from '../../utils/time'

export default function AdminAuditLogs() {
  const toast = useToast()
  const [logs, setLogs] = useState([])
  const [actionFilter, setActionFilter] = useState('')
  const [page, setPage] = useState(1)
  const [pages, setPages] = useState(1)
  const [loading, setLoading] = useState(true)

  const load = async (p = page, action = actionFilter) => {
    setLoading(true)
    try {
      const res = await api.get('/admin/audit-logs', {
        params: { page: p, per_page: 50, action: action || undefined },
      })
      setLogs(res.data.logs || [])
      setPages(res.data.pages || 1)
      setPage(res.data.page || 1)
    } catch (err) {
      toast.error(extractErrorMessage(err, 'Could not load audit logs'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load(1, '')
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const handleFilter = (e) => {
    e.preventDefault()
    load(1, actionFilter)
  }

  return (
    <div className="space-y-4">
      <form onSubmit={handleFilter} className="flex gap-2">
        <input
          value={actionFilter}
          onChange={(e) => setActionFilter(e.target.value)}
          placeholder="Filter by action (e.g. admin_update_user)"
          className="w-full max-w-sm rounded-lg border border-line bg-surface-alt px-3 py-2 text-sm text-paper placeholder:text-muted focus:border-signal/50"
        />
        <button type="submit" className="rounded-lg bg-surface-hi px-3 py-2 text-sm font-medium text-paper hover:brightness-110">
          Filter
        </button>
      </form>

      {loading ? (
        <div className="flex justify-center py-12">
          <Spinner />
        </div>
      ) : (
        <ul className="divide-y divide-line rounded-xl border border-line">
          {logs.map((log) => (
            <li key={log.id} className="flex items-start gap-3 px-3.5 py-2.5 text-sm">
              <span
                className={`mt-0.5 h-1.5 w-1.5 shrink-0 rounded-full ${log.status === 'failure' ? 'bg-danger' : 'bg-signal'}`}
              />
              <div className="min-w-0 flex-1">
                <p className="text-paper">
                  <span className="font-medium">{log.action}</span>
                  {log.resource_type && <span className="text-muted"> · {log.resource_type} #{log.resource_id}</span>}
                </p>
                <p className="text-xs text-muted">
                  User #{log.user_id ?? '—'} · {log.ip_address || 'unknown IP'} · {formatRelative(log.created_at)}
                </p>
              </div>
            </li>
          ))}
          {logs.length === 0 && <li className="px-3.5 py-8 text-center text-muted">No audit log entries found.</li>}
        </ul>
      )}

      {pages > 1 && (
        <div className="flex items-center justify-center gap-3 text-sm">
          <button
            disabled={page <= 1}
            onClick={() => load(page - 1, actionFilter)}
            className="rounded-md px-2 py-1 text-muted hover:text-paper disabled:opacity-40"
          >
            Previous
          </button>
          <span className="text-muted">
            Page {page} of {pages}
          </span>
          <button
            disabled={page >= pages}
            onClick={() => load(page + 1, actionFilter)}
            className="rounded-md px-2 py-1 text-muted hover:text-paper disabled:opacity-40"
          >
            Next
          </button>
        </div>
      )}
    </div>
  )
}
