import { useEffect, useState } from 'react'
import { Line } from 'react-chartjs-2'
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
} from 'chart.js'
import api from '../api/axios'

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Legend)

const chartOptions = {
  responsive: true,
  plugins: { legend: { labels: { color: '#cbd5e1' } } },
  scales: {
    x: { ticks: { color: '#94a3b8' }, grid: { color: '#1f2a44' } },
    y: { ticks: { color: '#94a3b8' }, grid: { color: '#1f2a44' } },
  },
}

export default function Analytics() {
  const [zones, setZones] = useState([])
  const [selectedZone, setSelectedZone] = useState('')
  const [prediction, setPrediction] = useState(null)
  const [chatInput, setChatInput] = useState('')
  const [chatLog, setChatLog] = useState([
    { from: 'ai', text: "Hi! I'm the Stadium Assistant. Ask me about gate crowd levels or safety." },
  ])

  useEffect(() => {
    api.get('/zones').then((res) => {
      setZones(res.data)
      if (res.data.length) setSelectedZone(res.data[0].zone_name)
    })
  }, [])

  useEffect(() => {
    if (!selectedZone) return
    api.get(`/predict/${encodeURIComponent(selectedZone)}`).then((res) => setPrediction(res.data))
  }, [selectedZone])

  const sendChat = async (e) => {
    e.preventDefault()
    if (!chatInput.trim()) return
    const userMsg = chatInput
    setChatLog((log) => [...log, { from: 'user', text: userMsg }])
    setChatInput('')
    try {
      const res = await api.post('/assistant/chat', { message: userMsg })
      setChatLog((log) => [...log, { from: 'ai', text: res.data.reply }])
    } catch {
      setChatLog((log) => [...log, { from: 'ai', text: 'Sorry, I could not process that.' }])
    }
  }

  const predictionChart = prediction
    ? {
        labels: ['Now', '+10 min', '+20 min', '+30 min'],
        datasets: [
          {
            label: `${prediction.zone} projected visitors`,
            data: [
              prediction.current_people,
              Math.round(prediction.current_people + (prediction.predicted_people_30min - prediction.current_people) / 3),
              Math.round(prediction.current_people + (2 * (prediction.predicted_people_30min - prediction.current_people)) / 3),
              prediction.predicted_people_30min,
            ],
            borderColor: '#22d3ee',
            backgroundColor: 'rgba(34,211,238,0.15)',
            tension: 0.35,
          },
        ],
      }
    : null

  return (
    <div className="p-6 space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Analytics & Predictions</h2>
        <p className="text-slate-400 text-sm">ML-based crowd growth prediction and the AI stadium assistant.</p>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="card">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-semibold">Crowd Prediction (Next 30 min)</h3>
            <select className="input w-auto" value={selectedZone} onChange={(e) => setSelectedZone(e.target.value)}>
              {zones.map((z) => (
                <option key={z.id} value={z.zone_name}>
                  {z.zone_name}
                </option>
              ))}
            </select>
          </div>
          {predictionChart && <Line options={chartOptions} data={predictionChart} />}
          {prediction && (
            <div className="mt-4 grid grid-cols-2 gap-3 text-sm">
              <div>
                <p className="text-slate-400">Predicted Increase</p>
                <p className="font-semibold">{prediction.predicted_increase_percent}%</p>
              </div>
              <div>
                <p className="text-slate-400">Risk</p>
                <p className="font-semibold">{prediction.risk}</p>
              </div>
            </div>
          )}
        </div>

        <div className="card flex flex-col h-[420px]">
          <h3 className="font-semibold mb-3">AI Stadium Assistant</h3>
          <div className="flex-1 overflow-y-auto space-y-3 pr-1">
            {chatLog.map((m, i) => (
              <div
                key={i}
                className={`text-sm rounded-lg px-3 py-2 max-w-[85%] ${
                  m.from === 'ai'
                    ? 'bg-stadium-border/60 text-slate-200'
                    : 'bg-cyan-500/20 text-cyan-100 ml-auto'
                }`}
              >
                {m.text}
              </div>
            ))}
          </div>
          <form onSubmit={sendChat} className="mt-3 flex gap-2">
            <input
              className="input"
              placeholder="Which gate has less crowd?"
              value={chatInput}
              onChange={(e) => setChatInput(e.target.value)}
            />
            <button className="btn-primary" type="submit">
              Send
            </button>
          </form>
        </div>
      </div>
    </div>
  )
}
