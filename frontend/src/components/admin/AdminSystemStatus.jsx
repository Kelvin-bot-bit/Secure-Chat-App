import { useEffect, useState } from 'react'
import { api, extractErrorMessage } from '../../lib/api'
import { useToast } from '../../context/ToastContext.jsx'
import Spinner from '../common/Spinner.jsx'
import { formatRelative } from '../../utils/time'

export default function AdminSystemStatus() {
  const toast = useToast()
  const [status, setStatus] = useState(null)
  const [loading, setLoading] = useState(true)

  const load = () => {
    setLoading(true)
    api
      .get('/admin/system-status')
      .then((res) => setStatus(res.data))
      .catch((err) => toast.error(extractErrorMessage(err, 'Could not load system status')))
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  if (loading) {
    return (
      <div className="flex justify-center py-12">
        <Spinner />
      </div>
    )
  }

  if (!status) return <p className="text-sm text-muted">System status unavailable right now.</p>

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3 rounded-xl border border-line bg-surface px-4 py-3.5">
        <span className={`h-2.5 w-2.5 rounded-full ${status.database === 'connected' ? 'bg-signal' : 'bg-danger'}`} />
        <div>
          <p className="text-sm font-medium text-paper">
            Database {status.database === 'connected' ? 'connected' : 'disconnected'}
          </p>
          <p className="text-xs text-muted">Checked {formatRelative(status.server_time)}</p>
        </div>
        <button onClick={load} className="ml-auto rounded-md px-2 py-1 text-xs text-muted hover:text-paper">
          Refresh
        </button>
      </div>

      <div>
        <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted">Recent errors</p>
        {status.recent_errors?.length > 0 ? (
          <ul className="divide-y divide-line rounded-xl border border-line">
            {status.recent_errors.map((err) => (
              <li key={err.id} className="px-3.5 py-2.5 text-sm">
                <p className="text-danger">{err.action}</p>
                <p className="text-xs text-muted">
                  User #{err.user_id ?? '—'} · {formatRelative(err.created_at)}
                </p>
              </li>
            ))}
          </ul>
        ) : (
          <p className="rounded-xl border border-line px-3.5 py-6 text-center text-sm text-muted">
            No recent errors — nothing logged with a failure status.
          </p>
        )}
      </div>
    </div>
  )
}
