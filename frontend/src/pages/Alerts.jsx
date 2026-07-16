import { useEffect, useState } from 'react'
import api from '../api/axios'

const severityStyles = {
  CRITICAL: 'border-red-500/40 bg-red-500/10 text-red-300',
  WARNING: 'border-yellow-500/40 bg-yellow-500/10 text-yellow-300',
  INFO: 'border-cyan-500/40 bg-cyan-500/10 text-cyan-300',
}

export default function Alerts() {
  const [alerts, setAlerts] = useState([])
  const [loading, setLoading] = useState(true)

  const load = async () => {
    const res = await api.get('/alerts', { params: { resolved: false } })
    setAlerts(res.data)
    setLoading(false)
  }

  useEffect(() => {
    load()
    const interval = setInterval(load, 10000)
    return () => clearInterval(interval)
  }, [])

  const resolve = async (id) => {
    await api.post(`/alerts/${id}/resolve`)
    load()
  }

  return (
    <div className="p-6 space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Emergency Alerts</h2>
        <p className="text-slate-400 text-sm">Live alerts triggered when crowd density exceeds safe thresholds.</p>
      </div>

      {loading && <p className="text-slate-500 text-sm">Loading alerts...</p>}
      {!loading && alerts.length === 0 && (
        <div className="card text-slate-400 text-sm">✅ No active alerts. All zones within safe limits.</div>
      )}

      <div className="space-y-3">
        {alerts.map((a) => (
          <div key={a.id} className={`card border ${severityStyles[a.severity] || ''}`}>
            <div className="flex items-start justify-between gap-4">
              <div>
                <p className="font-semibold">
                  {a.severity === 'CRITICAL' ? '🚨' : a.severity === 'WARNING' ? '⚠️' : 'ℹ️'} {a.type.replace('_', ' ')}
                  {a.zone_name ? ` · ${a.zone_name}` : ''}
                </p>
                <p className="text-sm mt-1 text-slate-300">{a.message}</p>
                <p className="text-xs text-slate-500 mt-2">{new Date(a.time).toLocaleString()}</p>
              </div>
              <button className="btn-secondary text-xs shrink-0" onClick={() => resolve(a.id)}>
                Resolve
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
