import { useEffect, useState } from 'react'
import { Line, Bar } from 'react-chartjs-2'
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Title,
  Tooltip,
  Legend,
} from 'chart.js'
import api from '../api/axios'
import StatusBadge from '../components/StatusBadge'

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, BarElement, Title, Tooltip, Legend)

const chartOptions = {
  responsive: true,
  plugins: { legend: { labels: { color: '#cbd5e1' } } },
  scales: {
    x: { ticks: { color: '#94a3b8' }, grid: { color: '#1f2a44' } },
    y: { ticks: { color: '#94a3b8' }, grid: { color: '#1f2a44' } },
  },
}

export default function Dashboard() {
  const [summary, setSummary] = useState(null)
  const [error, setError] = useState('')

  const load = async () => {
    try {
      const res = await api.get('/dashboard/summary')
      setSummary(res.data)
      setError('')
    } catch (err) {
      setError('Could not reach backend API. Is it running on the configured VITE_API_BASE_URL?')
    }
  }

  useEffect(() => {
    load()
    const interval = setInterval(load, 15000)
    return () => clearInterval(interval)
  }, [])

  const cards = summary
    ? [
        { label: 'Total Visitors', value: summary.total_visitors.toLocaleString() },
        { label: 'Active Zones', value: summary.active_zones },
        { label: 'Safety Score', value: `${summary.safety_score}%` },
        { label: 'Active Alerts', value: summary.active_alerts },
      ]
    : []

  const zoneLabels = summary?.zones.map((z) => z.name) || []
  const zoneData = summary?.zones.map((z) => (z.capacity ? Math.round((z.current / z.capacity) * 100) : 0)) || []

  const flowData = {
    labels: zoneLabels,
    datasets: [
      {
        label: 'Current Visitors',
        data: summary?.zones.map((z) => z.current) || [],
        borderColor: '#22d3ee',
        backgroundColor: 'rgba(34,211,238,0.2)',
        tension: 0.35,
      },
    ],
  }

  const comparisonData = {
    labels: zoneLabels,
    datasets: [
      {
        label: '% Occupancy',
        data: zoneData,
        backgroundColor: zoneData.map((v) => (v >= 75 ? '#ef4444' : v >= 40 ? '#eab308' : '#22c55e')),
      },
    ],
  }

  return (
    <div className="p-6 space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Admin Dashboard</h2>
        <p className="text-slate-400 text-sm">Live overview of all stadium zones and safety status.</p>
      </div>

      {error && <div className="card border-red-500/40 text-red-300 text-sm">{error}</div>}

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {cards.map((c) => (
          <div key={c.label} className="card">
            <p className="text-slate-400 text-sm">{c.label}</p>
            <p className="text-3xl font-bold mt-1">{c.value}</p>
          </div>
        ))}
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="card">
          <h3 className="font-semibold mb-4">Visitor Flow by Zone</h3>
          <Line options={chartOptions} data={flowData} />
        </div>
        <div className="card">
          <h3 className="font-semibold mb-4">Zone Occupancy Comparison</h3>
          <Bar options={chartOptions} data={comparisonData} />
        </div>
      </div>

      <div className="card">
        <h3 className="font-semibold mb-4">Zone Status</h3>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {summary?.zones.map((z) => (
            <div key={z.name} className="border border-stadium-border rounded-lg p-4">
              <div className="flex justify-between items-start mb-2">
                <span className="font-medium">{z.name}</span>
                <StatusBadge status={z.status} />
              </div>
              <p className="text-sm text-slate-400">
                {z.current.toLocaleString()} / {z.capacity.toLocaleString()} (
                {z.capacity ? Math.round((z.current / z.capacity) * 100) : 0}%)
              </p>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
