import { NavLink } from 'react-router-dom'

const links = [
  { to: '/', label: 'Dashboard', icon: '📊' },
  { to: '/crowd-detection', label: 'Crowd Detection', icon: '🎯' },
  { to: '/stadium-map', label: 'Stadium Map', icon: '🗺️' },
  { to: '/analytics', label: 'Analytics', icon: '📈' },
  { to: '/alerts', label: 'Alerts', icon: '🚨' },
  { to: '/tournaments', label: 'Tournaments', icon: '🏆' },
]

export default function Sidebar() {
  return (
    <aside className="w-60 shrink-0 bg-stadium-panel border-r border-stadium-border min-h-screen p-4 hidden md:block">
      <div className="flex items-center gap-2 mb-8 px-2">
        <span className="text-2xl">🏟️</span>
        <div>
          <div className="font-bold text-sm leading-tight">STADIUM</div>
          <div className="font-bold text-sm leading-tight text-cyan-400">GUARDIAN AI</div>
        </div>
      </div>
      <nav className="space-y-1">
        {links.map((l) => (
          <NavLink
            key={l.to}
            to={l.to}
            end={l.to === '/'}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                isActive
                  ? 'bg-cyan-500/15 text-cyan-400 border border-cyan-500/30'
                  : 'text-slate-300 hover:bg-stadium-border/60'
              }`
            }
          >
            <span aria-hidden="true">{l.icon}</span>
            <span>{l.label}</span>
          </NavLink>
        ))}
      </nav>
    </aside>
  )
}
