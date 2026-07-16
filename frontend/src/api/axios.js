import axios from 'axios'

// Defaults to a relative "/api" path: the backend serves this frontend from
// the same origin (see backend/main.py's static-file mount), so requests
// naturally reach it with no build-time URL needed at all. In local dev,
// vite.config.js proxies "/api" to a standalone backend on :8000.
//
// If you're instead deploying the frontend and backend as two SEPARATE
// services, set VITE_API_BASE_URL to the backend's full URL at build time
// (Vite inlines it into the bundle then — see DEPLOYMENT.md).
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api'

const api = axios.create({
  baseURL: API_BASE_URL,
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('sg_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401) {
      localStorage.removeItem('sg_token')
    }
    return Promise.reject(error)
  }
)

export default api
