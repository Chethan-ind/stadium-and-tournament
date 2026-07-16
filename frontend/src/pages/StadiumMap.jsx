import { useEffect, useState } from 'react'
import api from '../api/axios'
import StatusBadge from '../components/StatusBadge'

const positions = {
  'Entrance Gate A': { top: '10%', left: '20%' },
  'Entrance Gate B': { top: '10%', left: '75%' },
  'Entrance Gate C': { top: '85%', left: '20%' },
  'Food Court': { top: '45%', left: '50%' },
  'Parking Area': { top: '85%', left: '75%' },
  'Exit Zone': { top: '45%', left: '10%' },
}

export default function StadiumMap() {
  const [zones, setZones] = useState([])
  const [selected, setSelected] = useState(null)
  const [gateInput, setGateInput] = useState({ 'Gate A': 90, 'Gate B': 40, 'Gate C': 55 })
  const [recommendation, setRecommendation] = useState(null)

  const load = async () => {
    const res = await api.get('/zones')
    setZones(res.data)
  }

  useEffect(() => {
    load()
    const interval = setInterval(load, 15000)
    return () => clearInterval(interval)
  }, [])

  const getRecommendation = async () => {
    const res = await api.post('/gates/recommend', { gates: gateInput })
    setRecommendation(res.data)
  }

  return (
    <div className="p-6 space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Interactive Stadium Map</h2>
        <p className="text-slate-400 text-sm">Click a zone to see live detail. Colors reflect crowd status.</p>
      </div>

      <div className="grid lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 card relative h-[420px] overflow-hidden">
          <div className="absolute inset-8 border-2 border-dashed border-stadium-border rounded-full flex items-center justify-center text-slate-600 text-sm">
            FIELD
          </div>
          {zones.map((z) => {
            const pos = positions[z.zone_name] || { top: '50%', left: '50%' }
            const color =
              z.status === 'HIGH' ? 'bg-red-500' : z.status === 'MEDIUM' ? 'bg-yellow-500' : 'bg-green-500'
            return (
              <button
                key={z.id}
                onClick={() => setSelected(z)}
                style={{ top: pos.top, left: pos.left }}
                className={`absolute -translate-x-1/2 -translate-y-1/2 w-4 h-4 rounded-full ${color} ring-4 ring-white/10 hover:scale-125 transition-transform`}
                title={z.zone_name}
              />
            )
          })}
        </div>

        <div className="card">
          <h3 className="font-semibold mb-3">Zone Detail</h3>
          {selected ? (
            <div className="space-y-2">
              <p className="font-medium">{selected.zone_name}</p>
              <StatusBadge status={selected.status} />
              <p className="text-sm text-slate-400">
                Capacity: {selected.current_people.toLocaleString()} / {selected.capacity.toLocaleString()}
              </p>
            </div>
          ) : (
            <p className="text-sm text-slate-500">Select a zone marker to view details.</p>
          )}
        </div>
      </div>

      <div className="card max-w-xl">
        <h3 className="font-semibold mb-3">Smart Gate Recommendation</h3>
        <div className="grid grid-cols-3 gap-3 mb-3">
          {Object.keys(gateInput).map((gate) => (
            <div key={gate}>
              <label className="text-xs text-slate-400">{gate} (%)</label>
              <input
                className="input"
                type="number"
                min="0"
                max="100"
                value={gateInput[gate]}
                onChange={(e) => setGateInput({ ...gateInput, [gate]: Number(e.target.value) })}
              />
            </div>
          ))}
        </div>
        <button className="btn-primary" onClick={getRecommendation}>
          Get Recommendation
        </button>
        {recommendation && (
          <div className="mt-4 text-sm border border-cyan-500/30 bg-cyan-500/10 rounded-lg p-3">
            <p>
              Redirect visitors to <span className="font-semibold text-cyan-400">{recommendation.recommended_gate}</span>
            </p>
            <p className="text-slate-400 mt-1">{recommendation.reason}</p>
            <p className="text-slate-400 mt-1">
              Expected congestion reduction: {recommendation.expected_congestion_reduction}%
            </p>
          </div>
        )}
      </div>
    </div>
  )
}
