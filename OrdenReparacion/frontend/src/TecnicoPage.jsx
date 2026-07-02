import { useState, useEffect } from 'react'
import { authFetch, API_URL } from './App'

function TecnicoPage() {
  const [ordenes, setOrdenes] = useState([])
  const [loading, setLoading] = useState(false)
  const [notasEdit, setNotasEdit] = useState({})

  useEffect(() => {
    fetchOrdenes()
  }, [])

  function fetchOrdenes() {
    setLoading(true)
    authFetch(API_URL + 'tecnicos/')
      .then(r => r.json())
      .then(data => {
        setOrdenes(data)
        const notes = {}
        data.forEach(o => { notes[o.id] = o.tecnico_notas || '' })
        setNotasEdit(notes)
      })
      .catch(() => alert('Error al cargar órdenes'))
      .finally(() => setLoading(false))
  }

  function handleAction(o, action) {
    const body = { estado: action.next_estado }
    if (action.requires_notas) {
      body.tecnico_notas = notasEdit[o.id] || ''
    }
    authFetch(API_URL + `tecnicos/${o.id}/`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    })
      .then(r => {
        if (!r.ok) throw new Error()
        fetchOrdenes()
      })
      .catch(() => alert('Error al actualizar la orden'))
  }

  return (
    <div className="tecnico-panel">
      <h2>Órdenes de Reparación</h2>
      <button className="btn-refresh" onClick={fetchOrdenes}>Actualizar lista</button>
      {loading && <p>Cargando...</p>}
      {!loading && ordenes.length === 0 && <p>No hay órdenes registradas.</p>}
      <div className="ordenes-list">
        {ordenes.map(o => (
          <div key={o.id} className={`orden-card estado-${o.estado.replace(/\s+/g, '-')}`}>
            <div className="orden-header">
              <span className="orden-id">#{o.id}</span>
              <span className="orden-estado">{o.estado}</span>
            </div>
            <div className="orden-body">
              <p><strong>Cliente:</strong> {o.cliente_nombre}</p>
              <p><strong>Tel:</strong> {o.cliente_telefono}</p>
              <p><strong>Equipo:</strong> {o.dispositivo_tipo} - {o.dispositivo_marca} {o.dispositivo_modelo}</p>
              <p><strong>Fallo:</strong> {o.observaciones}</p>
              {o.available_actions.map(action => (
                <div key={action.action} className="action-group">
                  {action.requires_notas && (
                    <textarea
                      placeholder="Notas del técnico..."
                      value={notasEdit[o.id] || ''}
                      onChange={e => setNotasEdit({ ...notasEdit, [o.id]: e.target.value })}
                    />
                  )}
                  <button
                    className={`btn-action btn-${action.action}`}
                    onClick={() => handleAction(o, action)}
                  >
                    {action.label}
                  </button>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

export default TecnicoPage
