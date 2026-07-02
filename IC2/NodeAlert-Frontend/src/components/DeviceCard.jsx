import { useState } from 'react'
import {
  Card, CardContent, Typography, Box, Chip, IconButton,
  Dialog, DialogTitle, DialogContent, DialogContentText, DialogActions, Button,
} from '@mui/material'
import MemoryIcon from '@mui/icons-material/Memory'
import DeleteIcon from '@mui/icons-material/Delete'
import { useNavigate } from 'react-router-dom'
import { deviceStatus, statusColor, formatValue } from '../utils/formatters'
import { deleteDevice } from '../services/api'

export default function DeviceCard({ device, readings, events, onDelete }) {
  const navigate = useNavigate()
  const [confirmOpen, setConfirmOpen] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const status = deviceStatus(device.last_seen)
  const color = statusColor(status)

  const deviceReadings = readings?.find((r) => r.device === device.id)
  const activeAlerts = events?.filter((e) => !e.resolved && e.device === device.id)?.length || 0

  const handleDelete = async () => {
    setDeleting(true)
    try {
      await deleteDevice(device.device_id)
      onDelete?.(device.id || device.device_id)
    } catch {
      // silent
    } finally {
      setDeleting(false)
      setConfirmOpen(false)
    }
  }

  return (
    <>
      <Card
        sx={{
          cursor: 'pointer',
          transition: 'all 0.2s',
          borderLeft: `4px solid ${color}`,
          '&:hover': {
            transform: 'translateY(-2px)',
            boxShadow: `0 4px 20px ${color}30`,
          },
        }}
        onClick={() => navigate(`/device/${device.device_id}`)}
      >
        <CardContent>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', mb: 1 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <MemoryIcon sx={{ color }} />
              <Box>
                <Typography variant="subtitle1" fontWeight={600}>
                  {device.name || device.device_id}
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  {device.device_id}
                </Typography>
              </Box>
            </Box>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
              <IconButton
                size="small"
                sx={{ color: '#64748b', '&:hover': { color: '#ff1744' } }}
                onClick={(e) => { e.stopPropagation(); setConfirmOpen(true) }}
              >
                <DeleteIcon fontSize="small" />
              </IconButton>
              <Chip
                label={status}
                size="small"
                sx={{
                  bgcolor: `${color}20`,
                  color,
                  fontWeight: 600,
                  border: `1px solid ${color}`,
                }}
              />
            </Box>
          </Box>
          <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 0.5, mt: 1 }}>
            <Typography variant="caption" color="text.secondary">Temperatura</Typography>
            <Typography variant="body2" sx={{ fontFamily: '"Roboto Mono", monospace' }} align="right">
              {formatValue(deviceReadings?.temperature, '°C')}
            </Typography>
            <Typography variant="caption" color="text.secondary">Humedad</Typography>
            <Typography variant="body2" sx={{ fontFamily: '"Roboto Mono", monospace' }} align="right">
              {formatValue(deviceReadings?.humidity, '%')}
            </Typography>
            <Typography variant="caption" color="text.secondary">Gas</Typography>
            <Typography variant="body2" sx={{ fontFamily: '"Roboto Mono", monospace' }} align="right">
              {formatValue(deviceReadings?.gas_ppm, 'ppm')}
            </Typography>
            <Typography variant="caption" color="text.secondary">Flama</Typography>
            <Typography variant="body2" sx={{ fontFamily: '"Roboto Mono", monospace', fontWeight: 700 }} align="right">
              {deviceReadings?.flame === 0
                ? <Box component="span" sx={{ color: '#ff1744' }}>DETECTADA</Box>
                : <Box component="span" sx={{ color: '#00e676' }}>NO</Box>
              }
            </Typography>
          </Box>
          {activeAlerts > 0 && (
            <Chip
              label={`${activeAlerts} alerta${activeAlerts > 1 ? 's' : ''}`}
              size="small"
              color="error"
              sx={{ mt: 1 }}
            />
          )}
        </CardContent>
      </Card>
      <Dialog open={confirmOpen} onClose={() => setConfirmOpen(false)}>
        <DialogTitle>Eliminar dispositivo</DialogTitle>
        <DialogContent>
          <DialogContentText>
            ¿Estás seguro de eliminar <strong>{device.name || device.device_id}</strong>?
            Se borrarán todas sus lecturas y eventos.
          </DialogContentText>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setConfirmOpen(false)} disabled={deleting}>Cancelar</Button>
          <Button onClick={handleDelete} variant="contained" color="error" disabled={deleting}>
            {deleting ? 'Eliminando...' : 'Eliminar'}
          </Button>
        </DialogActions>
      </Dialog>
    </>
  )
}