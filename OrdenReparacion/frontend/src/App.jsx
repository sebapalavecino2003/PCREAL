import { useState, useEffect } from 'react'
import LoginPage from './LoginPage'
import RecepcionPage from './RecepcionPage'
import TecnicoPage from './TecnicoPage'

const API_URL = 'http://localhost:8001/api/'
const TOKEN_KEY = 'auth_token'

function getToken() {
  return localStorage.getItem(TOKEN_KEY)
}

function authFetch(url, options = {}) {
  const token = getToken()
  const headers = { ...options.headers }
  if (token) {
    headers['Authorization'] = `Token ${token}`
  }
  return fetch(url, { ...options, headers })
}

function App() {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const token = getToken()
    if (!token) {
      setLoading(false)
      return
    }
    authFetch(API_URL + 'auth/me/')
      .then(r => r.ok ? r.json() : null)
      .then(data => {
        if (data) setUser(data)
        else localStorage.removeItem(TOKEN_KEY)
      })
      .catch(() => localStorage.removeItem(TOKEN_KEY))
      .finally(() => setLoading(false))
  }, [])

  function handleLogin(userData, token) {
    localStorage.setItem(TOKEN_KEY, token)
    setUser(userData)
  }

  function handleLogout() {
    authFetch(API_URL + 'auth/logout/', { method: 'POST' })
      .finally(() => {
        localStorage.removeItem(TOKEN_KEY)
        setUser(null)
      })
  }

  if (loading) return <div className="app"><p>Cargando...</p></div>
  if (!user) return <LoginPage onLogin={handleLogin} />

  return (
    <div className="app">
      <header className="header">
        <div className="header-top">
          <h1>Taller de Reparaciones</h1>
          <div className="user-info">
            <span>{user.username} ({user.rol})</span>
            <button className="btn-logout" onClick={handleLogout}>Salir</button>
          </div>
        </div>
      </header>
      {user.rol === 'recepcion' && <RecepcionPage />}
      {user.rol === 'tecnico' && <TecnicoPage />}
    </div>
  )
}

export { authFetch, API_URL }
export default App
