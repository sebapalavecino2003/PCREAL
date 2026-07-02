import { useState, useEffect, useRef, useCallback } from 'react'
import { authFetch, API_URL } from './App'

const INITIAL_FORM = {
  cliente_nombre: '',
  cliente_telefono: '',
  cliente_telefono_alt: '',
  cliente_email: '',
  local_nombre: '',
  local_direccion: '',
  local_contacto: '',
  receptor_nombre: '',
  dispositivo_tipo: '',
  dispositivo_marca: '',
  dispositivo_modelo: '',
  numero_serie_imei: '',
  estado_estetico: '',
  accesorios_incluidos: '',
  observaciones: '',
  firma: '',
}

function FormRow({ label, children }) {
  return (
    <div className="form-row">
      <label>{label}</label>
      {children}
    </div>
  )
}

function SignaturePad({ value, onChange }) {
  const canvasRef = useRef(null)
  const drawing = useRef(false)

  const getPos = useCallback((e) => {
    const canvas = canvasRef.current
    const rect = canvas.getBoundingClientRect()
    const clientX = e.touches ? e.touches[0].clientX : e.clientX
    const clientY = e.touches ? e.touches[0].clientY : e.clientY
    return {
      x: (clientX - rect.left) * (canvas.width / rect.width),
      y: (clientY - rect.top) * (canvas.height / rect.height),
    }
  }, [])

  const startDraw = useCallback((e) => {
    e.preventDefault()
    const ctx = canvasRef.current.getContext('2d')
    const pos = getPos(e)
    ctx.beginPath()
    ctx.moveTo(pos.x, pos.y)
    drawing.current = true
  }, [getPos])

  const draw = useCallback((e) => {
    e.preventDefault()
    if (!drawing.current) return
    const ctx = canvasRef.current.getContext('2d')
    const pos = getPos(e)
    ctx.lineWidth = 2
    ctx.lineCap = 'round'
    ctx.lineTo(pos.x, pos.y)
    ctx.stroke()
  }, [getPos])

  const stopDraw = useCallback((e) => {
    e.preventDefault()
    if (!drawing.current) return
    drawing.current = false
    onChange(canvasRef.current.toDataURL())
  }, [onChange])

  const clear = () => {
    const canvas = canvasRef.current
    const ctx = canvas.getContext('2d')
    ctx.clearRect(0, 0, canvas.width, canvas.height)
    onChange('')
  }

  return (
    <div className="signature-pad">
      <canvas
        ref={canvasRef}
        width={500}
        height={150}
        className="signature-canvas"
        onMouseDown={startDraw}
        onMouseMove={draw}
        onMouseUp={stopDraw}
        onMouseLeave={stopDraw}
        onTouchStart={startDraw}
        onTouchMove={draw}
        onTouchEnd={stopDraw}
      />
      {value && <p className="signature-ok">✓ Firma registrada</p>}
      <button type="button" className="btn-clear" onClick={clear}>Limpiar firma</button>
    </div>
  )
}

function RecepcionPage() {
  const [config, setConfig] = useState(null)
  const [form, setForm] = useState({ ...INITIAL_FORM })

  useEffect(() => {
    fetch(API_URL + 'config/')
      .then(r => r.json())
      .then(data => setConfig(data))
  }, [])

  function handleChange(e) {
    setForm({ ...form, [e.target.name]: e.target.value })
  }

  function setFirma(dataUrl) {
    setForm(prev => ({ ...prev, firma: dataUrl }))
  }

  function handleSubmit(e) {
    e.preventDefault()
    const payload = { ...form }
    delete payload.clausula_abandono
    authFetch(API_URL + 'recepcion/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    })
      .then(r => {
        if (!r.ok) throw new Error('Error al crear orden')
        return r.json()
      })
      .then(() => {
        setForm({ ...INITIAL_FORM })
        alert('Orden creada correctamente')
      })
      .catch(() => alert('Error al crear la orden'))
  }

  if (!config) return <p>Cargando configuración...</p>

  return (
    <form className="form" onSubmit={handleSubmit}>
      <div className="form-header">
        <h2>Nueva Orden de Reparación</h2>
        <button type="button" className="btn-print" onClick={() => alert('Imprimir')}>Imprimir</button>
      </div>

      <fieldset>
        <legend>Datos del Cliente</legend>
        <FormRow label="Nombre"><input name="cliente_nombre" value={form.cliente_nombre} onChange={handleChange} required /></FormRow>
        <FormRow label="Teléfono"><input name="cliente_telefono" value={form.cliente_telefono} onChange={handleChange} required /></FormRow>
        <FormRow label="Tel. Alternativo"><input name="cliente_telefono_alt" value={form.cliente_telefono_alt} onChange={handleChange} /></FormRow>
        <FormRow label="Email"><input type="email" name="cliente_email" value={form.cliente_email} onChange={handleChange} required /></FormRow>
      </fieldset>

      <fieldset>
        <legend>Local / Sucursal</legend>
        <FormRow label="Nombre"><input name="local_nombre" value={form.local_nombre} onChange={handleChange} required /></FormRow>
        <FormRow label="Dirección"><input name="local_direccion" value={form.local_direccion} onChange={handleChange} required /></FormRow>
        <FormRow label="Contacto"><input name="local_contacto" value={form.local_contacto} onChange={handleChange} required /></FormRow>
      </fieldset>

      <fieldset>
        <legend>Receptor</legend>
        <FormRow label="Recibió"><input name="receptor_nombre" value={form.receptor_nombre} onChange={handleChange} required /></FormRow>
      </fieldset>

      <fieldset>
        <legend>Dispositivo</legend>
        <FormRow label="Tipo"><input name="dispositivo_tipo" placeholder="Ej: Celular, Tablet, Notebook" value={form.dispositivo_tipo} onChange={handleChange} required /></FormRow>
        <FormRow label="Marca"><input name="dispositivo_marca" value={form.dispositivo_marca} onChange={handleChange} required /></FormRow>
        <FormRow label="Modelo"><input name="dispositivo_modelo" value={form.dispositivo_modelo} onChange={handleChange} required /></FormRow>
        <FormRow label="N° Serie / IMEI"><input name="numero_serie_imei" value={form.numero_serie_imei} onChange={handleChange} required /></FormRow>
        <FormRow label="Estado Estético"><textarea name="estado_estetico" value={form.estado_estetico} onChange={handleChange} placeholder="Rayas, golpes, etc." /></FormRow>
        <FormRow label="Accesorios"><textarea name="accesorios_incluidos" value={form.accesorios_incluidos} onChange={handleChange} placeholder="Cargador, funda, etc." /></FormRow>
      </fieldset>

      <fieldset>
        <legend>Observaciones</legend>
        <FormRow label="Detalle del problema">
          <textarea name="observaciones" value={form.observaciones} onChange={handleChange} placeholder="Primera impresión del cliente, posible problema, etc. para que el técnico sepa por dónde comenzar" />
        </FormRow>
      </fieldset>

      <fieldset>
        <legend>Términos</legend>
        <div className="clausula">
          <strong>Cláusula de Abandono:</strong>
          <p>{config.clausula_abandono}</p>
        </div>
      </fieldset>

      <fieldset>
        <legend>Firma del Cliente</legend>
        <SignaturePad value={form.firma} onChange={setFirma} />
      </fieldset>

      <button type="submit" className="btn-primary">Crear Orden</button>
    </form>
  )
}

export default RecepcionPage
