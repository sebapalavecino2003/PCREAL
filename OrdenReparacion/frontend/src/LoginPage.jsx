import { useState } from 'react'

const API_URL = 'http://localhost:8001/api/'

function LoginPage({ onLogin }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')

  function handleSubmit(e) {
    e.preventDefault()
    setError('')
    fetch(API_URL + 'auth/login/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password }),
    })
      .then(r => {
        if (!r.ok) throw new Error('Credenciales inválidas')
        return r.json()
      })
      .then(data => onLogin(data.user, data.token))
      .catch(() => setError('Usuario o contraseña incorrectos'))
  }

  return (
    <div className="login-wrapper">
      <form className="login-form" onSubmit={handleSubmit}>
        <h1>Taller de Reparaciones</h1>
        <p className="login-sub">Ingrese sus credenciales</p>
        {error && <p className="login-error">{error}</p>}
        <input
          type="text"
          placeholder="Usuario"
          value={username}
          onChange={e => setUsername(e.target.value)}
          required
          autoFocus
        />
        <input
          type="password"
          placeholder="Contraseña"
          value={password}
          onChange={e => setPassword(e.target.value)}
          required
        />
        <button type="submit">Ingresar</button>
      </form>
    </div>
  )
}

export default LoginPage
