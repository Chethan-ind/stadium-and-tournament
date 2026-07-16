import { useEffect, useState } from 'react'
import api from '../api/axios'
import StatusBadge from '../components/StatusBadge'

const matchStatusStyles = {
  SCHEDULED: 'border-cyan-500/30 bg-cyan-500/10 text-cyan-300',
  LIVE: 'border-red-500/40 bg-red-500/10 text-red-300',
  COMPLETED: 'border-slate-500/30 bg-slate-500/10 text-slate-300',
}

const emptyTournamentForm = { name: '', sport: 'Football', venue: '', start_date: '', end_date: '' }
const emptyMatchForm = { home_team: '', away_team: '', zone_name: '', match_time: '' }

function formatDateTime(iso) {
  if (!iso) return '—'
  return new Date(iso).toLocaleString(undefined, {
    month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit',
  })
}

function MatchStatusBadge({ status }) {
  return <span className={`badge border ${matchStatusStyles[status] || matchStatusStyles.SCHEDULED}`}>{status}</span>
}

function MatchRow({ match, onUpdate, onDelete }) {
  return (
    <div className="border border-stadium-border rounded-lg p-4 space-y-2">
      <div className="flex items-start justify-between gap-3 flex-wrap">
        <div>
          <p className="font-medium">
            {match.home_team} <span className="text-slate-500">vs</span> {match.away_team}
          </p>
          <p className="text-xs text-slate-500 mt-0.5">{formatDateTime(match.match_time)}</p>
        </div>
        <div className="flex items-center gap-2">
          <MatchStatusBadge status={match.status} />
          {match.status !== 'SCHEDULED' && (
            <span className="text-sm font-mono text-slate-300">
              {match.home_score} - {match.away_score}
            </span>
          )}
        </div>
      </div>

      {match.zone_name && (
        <div className="flex items-center gap-2 text-xs text-slate-400">
          <span>📍 {match.zone_name}</span>
          {match.zone_status && (
            <>
              <StatusBadge status={match.zone_status} />
              <span>
                {match.zone_current?.toLocaleString()} / {match.zone_capacity?.toLocaleString()}
              </span>
            </>
          )}
        </div>
      )}

      <div className="flex items-center gap-2 pt-1">
        {match.status === 'SCHEDULED' && (
          <button className="btn-secondary text-xs" onClick={() => onUpdate(match.id, { status: 'LIVE' })}>
            Start Match
          </button>
        )}
        {match.status === 'LIVE' && (
          <>
            <button
              className="btn-secondary text-xs"
              onClick={() => onUpdate(match.id, { home_score: match.home_score + 1 })}
            >
              +1 {match.home_team}
            </button>
            <button
              className="btn-secondary text-xs"
              onClick={() => onUpdate(match.id, { away_score: match.away_score + 1 })}
            >
              +1 {match.away_team}
            </button>
            <button className="btn-primary text-xs" onClick={() => onUpdate(match.id, { status: 'COMPLETED' })}>
              End Match
            </button>
          </>
        )}
        <button className="text-xs text-red-400 hover:text-red-300 ml-auto" onClick={() => onDelete(match.id)}>
          Delete
        </button>
      </div>
    </div>
  )
}

export default function TournamentDashboard() {
  const [summary, setSummary] = useState(null)
  const [tournaments, setTournaments] = useState([])
  const [zones, setZones] = useState([])
  const [selectedId, setSelectedId] = useState(null)
  const [detail, setDetail] = useState(null)
  const [error, setError] = useState('')

  const [showTournamentForm, setShowTournamentForm] = useState(false)
  const [tournamentForm, setTournamentForm] = useState(emptyTournamentForm)
  const [showMatchForm, setShowMatchForm] = useState(false)
  const [matchForm, setMatchForm] = useState(emptyMatchForm)
  const [formError, setFormError] = useState('')

  const loadAll = async () => {
    try {
      const [summaryRes, tournamentsRes, zonesRes] = await Promise.all([
        api.get('/tournaments/dashboard/summary'),
        api.get('/tournaments'),
        api.get('/zones'),
      ])
      setSummary(summaryRes.data)
      setTournaments(tournamentsRes.data)
      setZones(zonesRes.data)
      setError('')

      setSelectedId((prev) => prev ?? tournamentsRes.data[0]?.id ?? null)
    } catch (err) {
      setError('Could not reach backend API. Is it running on the configured VITE_API_BASE_URL?')
    }
  }

  const loadDetail = async (id) => {
    if (!id) {
      setDetail(null)
      return
    }
    try {
      const res = await api.get(`/tournaments/${id}`)
      setDetail(res.data)
    } catch (err) {
      setDetail(null)
    }
  }

  useEffect(() => {
    loadAll()
    const interval = setInterval(loadAll, 15000)
    return () => clearInterval(interval)
  }, [])

  useEffect(() => {
    loadDetail(selectedId)
    const interval = setInterval(() => loadDetail(selectedId), 15000)
    return () => clearInterval(interval)
  }, [selectedId])

  const createTournament = async () => {
    setFormError('')
    if (!tournamentForm.name || !tournamentForm.start_date || !tournamentForm.end_date) {
      setFormError('Name, start date, and end date are required.')
      return
    }
    try {
      const res = await api.post('/tournaments', tournamentForm)
      setShowTournamentForm(false)
      setTournamentForm(emptyTournamentForm)
      await loadAll()
      setSelectedId(res.data.id)
    } catch (err) {
      setFormError(err.response?.data?.detail || 'Could not create tournament.')
    }
  }

  const createMatch = async () => {
    setFormError('')
    if (!matchForm.home_team || !matchForm.away_team || !matchForm.match_time) {
      setFormError('Home team, away team, and match time are required.')
      return
    }
    try {
      const payload = { ...matchForm, zone_name: matchForm.zone_name || null }
      await api.post(`/tournaments/${selectedId}/matches`, payload)
      setShowMatchForm(false)
      setMatchForm(emptyMatchForm)
      await Promise.all([loadDetail(selectedId), loadAll()])
    } catch (err) {
      setFormError(err.response?.data?.detail || 'Could not create match.')
    }
  }

  const updateMatch = async (matchId, patch) => {
    try {
      await api.patch(`/tournaments/matches/${matchId}`, patch)
      await Promise.all([loadDetail(selectedId), loadAll()])
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not update match.')
    }
  }

  const deleteMatch = async (matchId) => {
    try {
      await api.delete(`/tournaments/matches/${matchId}`)
      await Promise.all([loadDetail(selectedId), loadAll()])
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not delete match.')
    }
  }

  const cards = summary
    ? [
        { label: 'Tournaments', value: summary.total_tournaments },
        { label: 'Live Matches', value: summary.live_matches },
        { label: 'Upcoming Matches', value: summary.upcoming_matches },
        { label: 'Completed Matches', value: summary.completed_matches },
      ]
    : []

  return (
    <div className="p-6 space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Tournament Operations</h2>
        <p className="text-slate-400 text-sm">Manage tournaments and matches, correlated with live zone crowd data.</p>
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

      {summary?.live_match_list?.length > 0 && (
        <div className="card">
          <h3 className="font-semibold mb-4">🔴 Live Now</h3>
          <div className="grid sm:grid-cols-2 gap-4">
            {summary.live_match_list.map((m) => (
              <MatchRow key={m.id} match={m} onUpdate={updateMatch} onDelete={deleteMatch} />
            ))}
          </div>
        </div>
      )}

      {summary?.next_match && (
        <div className="card border-cyan-500/30">
          <h3 className="font-semibold mb-2">⏭️ Next Up</h3>
          <p className="text-lg">
            {summary.next_match.home_team} <span className="text-slate-500">vs</span> {summary.next_match.away_team}
          </p>
          <p className="text-sm text-slate-400 mt-1">
            {formatDateTime(summary.next_match.match_time)}
            {summary.next_match.zone_name ? ` · ${summary.next_match.zone_name}` : ''}
          </p>
        </div>
      )}

      <div className="card">
        <div className="flex items-center justify-between flex-wrap gap-3 mb-4">
          <h3 className="font-semibold">Tournaments</h3>
          <button className="btn-primary text-sm" onClick={() => setShowTournamentForm((v) => !v)}>
            {showTournamentForm ? 'Cancel' : '+ New Tournament'}
          </button>
        </div>

        {showTournamentForm && (
          <div className="border border-stadium-border rounded-lg p-4 mb-4 space-y-3">
            {formError && <p className="text-red-400 text-xs">{formError}</p>}
            <div className="grid sm:grid-cols-2 gap-3">
              <input
                className="input" placeholder="Tournament name"
                value={tournamentForm.name}
                onChange={(e) => setTournamentForm({ ...tournamentForm, name: e.target.value })}
              />
              <input
                className="input" placeholder="Sport"
                value={tournamentForm.sport}
                onChange={(e) => setTournamentForm({ ...tournamentForm, sport: e.target.value })}
              />
              <input
                className="input" placeholder="Venue (optional)"
                value={tournamentForm.venue}
                onChange={(e) => setTournamentForm({ ...tournamentForm, venue: e.target.value })}
              />
              <div />
              <div>
                <label className="text-xs text-slate-400">Start date</label>
                <input
                  className="input" type="datetime-local"
                  value={tournamentForm.start_date}
                  onChange={(e) => setTournamentForm({ ...tournamentForm, start_date: e.target.value })}
                />
              </div>
              <div>
                <label className="text-xs text-slate-400">End date</label>
                <input
                  className="input" type="datetime-local"
                  value={tournamentForm.end_date}
                  onChange={(e) => setTournamentForm({ ...tournamentForm, end_date: e.target.value })}
                />
              </div>
            </div>
            <button className="btn-primary text-sm" onClick={createTournament}>
              Create Tournament
            </button>
          </div>
        )}

        {tournaments.length === 0 && !showTournamentForm && (
          <p className="text-sm text-slate-500">No tournaments yet. Create one to get started.</p>
        )}

        <div className="flex flex-wrap gap-2">
          {tournaments.map((t) => (
            <button
              key={t.id}
              onClick={() => setSelectedId(t.id)}
              className={`px-3 py-2 rounded-lg text-sm border transition-colors ${
                selectedId === t.id
                  ? 'bg-cyan-500/15 text-cyan-400 border-cyan-500/30'
                  : 'border-stadium-border text-slate-300 hover:bg-stadium-border/60'
              }`}
            >
              {t.name} <span className="text-xs opacity-70">· {t.status}</span>
            </button>
          ))}
        </div>
      </div>

      {detail && (
        <div className="card">
          <div className="flex items-center justify-between flex-wrap gap-3 mb-1">
            <div>
              <h3 className="font-semibold">{detail.name}</h3>
              <p className="text-xs text-slate-500">
                {detail.sport}{detail.venue ? ` · ${detail.venue}` : ''} · {formatDateTime(detail.start_date)} –{' '}
                {formatDateTime(detail.end_date)}
              </p>
            </div>
            <button className="btn-secondary text-sm" onClick={() => setShowMatchForm((v) => !v)}>
              {showMatchForm ? 'Cancel' : '+ Add Match'}
            </button>
          </div>

          {showMatchForm && (
            <div className="border border-stadium-border rounded-lg p-4 my-4 space-y-3">
              {formError && <p className="text-red-400 text-xs">{formError}</p>}
              <div className="grid sm:grid-cols-2 gap-3">
                <input
                  className="input" placeholder="Home team"
                  value={matchForm.home_team}
                  onChange={(e) => setMatchForm({ ...matchForm, home_team: e.target.value })}
                />
                <input
                  className="input" placeholder="Away team"
                  value={matchForm.away_team}
                  onChange={(e) => setMatchForm({ ...matchForm, away_team: e.target.value })}
                />
                <div>
                  <label className="text-xs text-slate-400">Match time</label>
                  <input
                    className="input" type="datetime-local"
                    value={matchForm.match_time}
                    onChange={(e) => setMatchForm({ ...matchForm, match_time: e.target.value })}
                  />
                </div>
                <div>
                  <label className="text-xs text-slate-400">Linked zone (optional)</label>
                  <select
                    className="input"
                    value={matchForm.zone_name}
                    onChange={(e) => setMatchForm({ ...matchForm, zone_name: e.target.value })}
                  >
                    <option value="">None</option>
                    {zones.map((z) => (
                      <option key={z.id} value={z.zone_name}>{z.zone_name}</option>
                    ))}
                  </select>
                </div>
              </div>
              <button className="btn-primary text-sm" onClick={createMatch}>
                Add Match
              </button>
            </div>
          )}

          <div className="grid sm:grid-cols-2 gap-4 mt-4">
            {detail.matches.length === 0 ? (
              <p className="text-sm text-slate-500">No matches scheduled yet.</p>
            ) : (
              [...detail.matches]
                .sort((a, b) => new Date(a.match_time) - new Date(b.match_time))
                .map((m) => <MatchRow key={m.id} match={m} onUpdate={updateMatch} onDelete={deleteMatch} />)
            )}
          </div>
        </div>
      )}
    </div>
  )
}
