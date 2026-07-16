import { useNavigate } from 'react-router-dom'

export default function Navbar({ user, onLogout }) {
  const navigate = useNavigate()

  return (
    <header className="h-16 border-b border-stadium-border bg-stadium-panel/60 backdrop-blur flex items-center justify-between px-6 sticky top-0 z-10">
      <h1 className="text-lg font-bold tracking-wide">STADIUM GUARDIAN AI</h1>
      <div className="flex items-center gap-4">
        {user ? (
          <>
            <span className="text-sm text-slate-300 hidden sm:inline">
              {user.name} · <span className="text-cyan-400">{user.role}</span>
            </span>
            <button
              className="btn-secondary text-sm"
              onClick={() => {
                onLogout()
                navigate('/login')
              }}
            >
              Logout
            </button>
          </>
        ) : (
          <button className="btn-primary text-sm" onClick={() => navigate('/login')}>
            Login
          </button>
        )}
      </div>
    </header>
  )
}
