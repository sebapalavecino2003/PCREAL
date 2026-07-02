import { useState, useEffect } from 'react'
import { useParams, Link } from 'react-router-dom'
import { getNode, getNodeTelemetry, getNodeConfig, sendCommand, updateConfig } from '../api'
import { displayName } from '../localNames'
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from 'recharts'

const sensorConfig = {
  flame: { label: 'Flame', unit: '', color: '#f39c12', dataKey: 'flame' },
  temperature: { label: 'Temperature', unit: '°C', color: '#e74c3c', dataKey: 'temperature' },
  gas: { label: 'Gas (ppm)', unit: 'ppm', color: '#e67e22', dataKey: 'gas' },
}

function formatTime(ts) {
  const d = new Date(ts + 'Z')
  return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
}

export default function NodeDetail() {
  const { nodeId } = useParams()
  const [node, setNode] = useState(null)
  const [telemetry, setTelemetry] = useState([])
  const [loading, setLoading] = useState(true)
  const [config, setConfig] = useState({
    flame_critical_value: 1,
    flame_critical_severity: 'critical',
    flame_critical_message: 'Llama detectada',
    gas_critical_value: 4000,
    gas_critical_severity: 'high',
    gas_critical_message: 'Nivel de gas peligroso',
    temp_critical_value: 50,
    temp_critical_severity: 'high',
    temp_critical_message: 'Temperatura peligrosa',
  })

  const fetch = () =>
    Promise.all([getNode(nodeId), getNodeTelemetry(nodeId, 50), getNodeConfig(nodeId).catch(() => ({}))])
      .then(([n, t, c]) => { setNode(n); setTelemetry(t); if (c && c.node_id) setConfig(c) })
      .catch(() => {})
      .then(() => setLoading(false))

  useEffect(() => { fetch(); const iv = setInterval(fetch, 10000); return () => clearInterval(iv) }, [nodeId])

  const handleConfig = async () => {
    await updateConfig(nodeId, config)
    fetch()
  }

  if (loading) return <div className="page-title">Loading node...</div>
  if (!node) return <div className="page-title">Node not found</div>

  const last = telemetry[0]
  const chartData = [...telemetry].reverse()

  return (
    <div>
      <div className="page-title">
        <Link to="/nodes" style={{ color: 'var(--text2)', fontWeight: 400 }}>Nodes</Link>
        <span style={{ color: 'var(--text2)', margin: '0 8px' }}>/</span>
        {displayName(node)}
      </div>

      <div className="detail-grid">
        <div className="card">
          <div className="card-title">Status</div>
          <span className={`badge ${node.is_online === 1 ? 'badge-online' : 'badge-offline'}`}>
            {node.is_online === 1 ? 'Online' : 'Offline'}
          </span>
          <div style={{ marginTop: 8, fontSize: '.85rem', color: 'var(--text2)' }}>
            Last seen: {node.last_seen ? new Date(node.last_seen + 'Z').toLocaleString() : '—'}
          </div>
        </div>

        <div className="card">
          <div className="card-title">Send Command</div>
          <div style={{ display: 'flex', gap: 4, flexWrap: 'wrap' }}>
            {['REBOOT', 'BUZZER_ON', 'BUZZER_OFF', 'AUTO'].map(c => (
              <button key={c} className="btn-primary btn-sm" onClick={() => sendCommand(nodeId, c)}>{c}</button>
            ))}
          </div>
        </div>
      </div>

      {last && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 14, marginBottom: 24 }}>
          {Object.entries(sensorConfig).map(([key, cfg]) => {
            const value = last[key]
            return (
              <div className="card" key={key}>
                <div className="card-title">{cfg.label}</div>
                <div className="card-value" style={{ color: cfg.color }}>
                  {value != null ? `${value}${cfg.unit}` : '—'}
                </div>
              </div>
            )
          })}
        </div>
      )}

      <div className="detail-grid">
        <div className="card full">
          <div className="card-title">Alert Rules</div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 14 }}>
            {[
              { key: 'flame_critical', label: 'Flame Critical', color: '#f39c12' },
              { key: 'gas_critical', label: 'Gas Critical', color: '#e67e22' },
              { key: 'temp_critical', label: 'Temp Critical', color: '#e74c3c' },
            ].map(({ key, label, color }) => (
              <div key={key} className="card" style={{ padding: 12 }}>
                <div className="card-title" style={{ color, marginBottom: 8 }}>{label}</div>
                <div style={{ marginBottom: 6 }}>
                  <label style={{ fontSize: '.75rem', color: 'var(--text2)', display: 'block', marginBottom: 2 }}>Threshold</label>
                  <input type="number" value={config[key + '_value']}
                    onChange={e => setConfig(c => ({ ...c, [key + '_value']: +e.target.value }))} style={{ width: '100%' }} />
                </div>
                <div style={{ marginBottom: 6 }}>
                  <label style={{ fontSize: '.75rem', color: 'var(--text2)', display: 'block', marginBottom: 2 }}>Severity</label>
                  <select value={config[key + '_severity']}
                    onChange={e => setConfig(c => ({ ...c, [key + '_severity']: e.target.value }))} style={{ width: '100%' }}>
                    {['critical', 'high', 'medium', 'low'].map(s => <option key={s} value={s}>{s}</option>)}
                  </select>
                </div>
                <div>
                  <label style={{ fontSize: '.75rem', color: 'var(--text2)', display: 'block', marginBottom: 2 }}>Message</label>
                  <input value={config[key + '_message']}
                    onChange={e => setConfig(c => ({ ...c, [key + '_message']: e.target.value }))} style={{ width: '100%' }} />
                </div>
              </div>
            ))}
          </div>
          <button className="btn-primary btn-sm" style={{ marginTop: 12 }} onClick={handleConfig}>Apply Alert Rules</button>
        </div>
      </div>

      {chartData.length > 0 && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 16, margin: '16px 0' }}>
          {Object.entries(sensorConfig).map(([key, cfg]) => (
            <div className="card" key={key}>
              <div className="card-title">{cfg.label} over time</div>
              <ResponsiveContainer width="100%" height={200}>
                <LineChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                  <XAxis dataKey="timestamp" tickFormatter={formatTime} fontSize={11} stroke="var(--text2)" />
                  <YAxis fontSize={11} stroke="var(--text2)" />
                  <Tooltip
                    labelFormatter={l => new Date(l + 'Z').toLocaleString()}
                    formatter={v => [`${v}${cfg.unit}`, cfg.label]}
                  />
                  <Line type="monotone" dataKey={cfg.dataKey} stroke={cfg.color} dot={false} strokeWidth={2} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          ))}
        </div>
      )}

    </div>
  )
}
