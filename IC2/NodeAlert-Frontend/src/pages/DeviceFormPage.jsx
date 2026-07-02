import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  Box, Typography, TextField, Button, Paper, Grid, Alert,
} from '@mui/material'
import ArrowBackIcon from '@mui/icons-material/ArrowBack'
import SaveIcon from '@mui/icons-material/Save'
import { createDevice, updateDevice, getDevice } from '../services/api'

export default function DeviceFormPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const isEdit = Boolean(id)
  const [form, setForm] = useState({
    device_id: '',
    name: '',
    is_active: true,
  })
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    if (isEdit) {
      getDevice(id).then((d) => {
        setForm({
          device_id: d.device_id,
          name: d.name || '',
          is_active: d.is_active,
        })
      }).catch(() => setError('Error al cargar dispositivo'))
    }
  }, [id, isEdit])

  const handleChange = (field) => (e) => {
    setForm((prev) => ({ ...prev, [field]: e.target.value }))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setSaving(true)
    setError('')
    try {
      if (isEdit) {
        await updateDevice(id, form)
      } else {
        await createDevice(form)
      }
      navigate('/')
    } catch (err) {
      setError(err.response?.data?.detail || 'Error al guardar dispositivo')
    } finally {
      setSaving(false)
    }
  }

  return (
    <Box>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 3 }}>
        <Button startIcon={<ArrowBackIcon />} onClick={() => navigate('/')}>
          Volver
        </Button>
        <Typography variant="h5" fontWeight={700}>
          {isEdit ? 'Editar Dispositivo' : 'Nuevo Dispositivo'}
        </Typography>
      </Box>

      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}

      <Paper sx={{ p: 3, maxWidth: 500 }}>
        <form onSubmit={handleSubmit}>
          <Grid container spacing={2}>
            <Grid item xs={12}>
              <TextField
                label="ID del dispositivo"
                value={form.device_id}
                onChange={handleChange('device_id')}
                required
                fullWidth
                disabled={isEdit}
                helperText={isEdit ? 'No se puede cambiar el ID' : 'Ej: nodealert-04'}
              />
            </Grid>
            <Grid item xs={12}>
              <TextField
                label="Nombre"
                value={form.name}
                onChange={handleChange('name')}
                fullWidth
                placeholder="Ej: Dormitorio, Baño, Cocina"
              />
            </Grid>

          </Grid>
          <Box sx={{ mt: 3, display: 'flex', gap: 1 }}>
            <Button
              type="submit"
              variant="contained"
              startIcon={<SaveIcon />}
              disabled={saving || !form.device_id.trim()}
            >
              {saving ? 'Guardando...' : 'Guardar'}
            </Button>
            <Button variant="outlined" onClick={() => navigate('/')}>
              Cancelar
            </Button>
          </Box>
        </form>
      </Paper>
    </Box>
  )
}
