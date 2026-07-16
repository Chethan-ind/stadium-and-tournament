import { useState } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import Sidebar from './components/Sidebar'
import Navbar from './components/Navbar'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import CrowdDetection from './pages/CrowdDetection'
import StadiumMap from './pages/StadiumMap'
import Analytics from './pages/Analytics'
import Alerts from './pages/Alerts'
import TournamentDashboard from './pages/TournamentDashboard'

function Layout({ children, user, onLogout }) {
  return (
    <div className="flex min-h-screen">
      <Sidebar />
      <div className="flex-1 min-w-0">
        <Navbar user={user} onLogout={onLogout} />
        {children}
      </div>
    </div>
  )
}

export default function App() {
  const [token, setToken] = useState(localStorage.getItem('sg_token'))

  const handleLogin = (t) => setToken(t)
  const handleLogout = () => {
    localStorage.removeItem('sg_token')
    setToken(null)
  }

  // Demo mode: dashboard is viewable without login so judges can see it instantly.
  // Actions requiring auth (if any are added) can check `token`.
  const user = token ? { name: 'Stadium Admin', role: 'admin' } : null

  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login onLogin={handleLogin} />} />
        <Route
          path="/"
          element={
            <Layout user={user} onLogout={handleLogout}>
              <Dashboard />
            </Layout>
          }
        />
        <Route
          path="/crowd-detection"
          element={
            <Layout user={user} onLogout={handleLogout}>
              <CrowdDetection />
            </Layout>
          }
        />
        <Route
          path="/stadium-map"
          element={
            <Layout user={user} onLogout={handleLogout}>
              <StadiumMap />
            </Layout>
          }
        />
        <Route
          path="/analytics"
          element={
            <Layout user={user} onLogout={handleLogout}>
              <Analytics />
            </Layout>
          }
        />
        <Route
          path="/alerts"
          element={
            <Layout user={user} onLogout={handleLogout}>
              <Alerts />
            </Layout>
          }
        />
        <Route
          path="/tournaments"
          element={
            <Layout user={user} onLogout={handleLogout}>
              <TournamentDashboard />
            </Layout>
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  )
}
