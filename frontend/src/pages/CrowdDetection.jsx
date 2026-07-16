import { useState } from 'react'
import api from '../api/axios'
import StatusBadge from '../components/StatusBadge'

export default function CrowdDetection() {
  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState(null)
  const [zone, setZone] = useState('Entrance Gate A')
  const [capacity, setCapacity] = useState(500)
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleFileChange = (e) => {
    const f = e.target.files[0]
    if (!f) return
    setFile(f)
    setPreview(URL.createObjectURL(f))
    setResult(null)
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!file) return
    setLoading(true)
    setError('')
    try {
      const form = new FormData()
      form.append('image', file)
      form.append('zone', zone)
      form.append('capacity', capacity)
      const res = await api.post('/detect-crowd', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      setResult(res.data)
    } catch (err) {
      setError(err.response?.data?.detail || 'Detection failed.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="p-6 space-y-6 max-w-3xl">
      <div>
        <h2 className="text-2xl font-bold">AI Crowd Detection</h2>
        <p className="text-slate-400 text-sm">
          Upload a stadium image, CCTV frame, or video still. The AI model detects people and calculates
          crowd density.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="card space-y-4">
        <div className="grid sm:grid-cols-2 gap-4">
          <div>
            <label className="text-sm text-slate-300 mb-1 block">Zone</label>
            <input className="input" value={zone} onChange={(e) => setZone(e.target.value)} />
          </div>
          <div>
            <label className="text-sm text-slate-300 mb-1 block">Reference Capacity</label>
            <input
              className="input"
              type="number"
              min="1"
              value={capacity}
              onChange={(e) => setCapacity(e.target.value)}
            />
          </div>
        </div>

        <div>
          <label className="text-sm text-slate-300 mb-1 block">Image (JPEG / PNG / WEBP)</label>
          <input
            className="input file:bg-cyan-500 file:text-slate-900 file:border-0 file:rounded-md file:px-3 file:py-1.5 file:mr-3 file:font-semibold"
            type="file"
            accept="image/jpeg,image/png,image/webp"
            onChange={handleFileChange}
          />
        </div>

        {preview && (
          <img src={preview} alt="preview" className="rounded-lg max-h-64 object-cover border border-stadium-border" />
        )}

        {error && <p className="text-red-400 text-sm">{error}</p>}

        <button type="submit" disabled={!file || loading} className="btn-primary">
          {loading ? 'Analyzing...' : 'Run AI Detection'}
        </button>
      </form>

      {result && (
        <div className="card">
          <h3 className="font-semibold mb-4">Detection Result</h3>
          <div className="grid sm:grid-cols-3 gap-4">
            <div>
              <p className="text-slate-400 text-sm">Detected People</p>
              <p className="text-3xl font-bold">{result.people}</p>
            </div>
            <div>
              <p className="text-slate-400 text-sm">Crowd Level</p>
              <div className="mt-1"><StatusBadge status={result.density} /></div>
            </div>
            <div>
              <p className="text-slate-400 text-sm">Risk</p>
              <p className="text-xl font-semibold mt-1">{result.risk}</p>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
