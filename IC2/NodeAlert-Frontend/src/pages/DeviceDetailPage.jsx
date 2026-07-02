/**
 * Página de detalle de un dispositivo específico.
 *
 * Muestra información completa del nodo: métricas en tiempo real
 * (temperatura, humedad, gas, llama) mediante indicadores visuales,
 * gráficos históricos, alertas activas, historial de eventos,
 * acciones remotas y configuración de umbrales.
 *
 * Los datos se refrescan cada 5 segundos para mantener actualizadas
 * las lecturas y el estado del dispositivo.
 */
import { useState, useCallback } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  Box, Typography, Grid, IconButton,
} from '@mui/material'
import ArrowBackIcon from '@mui/icons-material/ArrowBack'
import MemoryIcon from '@mui/icons-material/Memory'
import DeviceThermostatIcon from '@mui/icons-material/DeviceThermostat'
import WaterDropIcon from '@mui/icons-material/WaterDrop'
import WhatshotIcon from '@mui/icons-material/Whatshot'
import AirIcon from '@mui/icons-material/Air'
import usePolling from '../hooks/usePolling'
import { getDevice, getReadings } from '../services/api'
import { deviceStatus, formatTimestamp, getSensorValue, readingsForChart, sensorThresholdStatus } from '../utils/formatters'
import SensorGauge from '../components/SensorGauge'
import SensorChart from '../components/SensorChart'
import DeviceActions from '../components/DeviceActions'
import StatusChip from '../components/StatusChip'

export default function DeviceDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [device, setDevice] = useState(null)
  const [readings, setReadings] = useState([])
  const fetchData = useCallback(async () => {
    try {
      const [devRes, readRes] = await Promise.all([
        getDevice(id),
        getReadings({ device_id: id, ordering: '-timestamp', page_size: 500 }),
      ])
      setDevice(devRes)
      setReadings(Array.isArray(readRes) ? readRes : readRes?.results || [])
    } catch {
      // Fallo silencioso: el polling reintentará en el próximo ciclo.
    }
  }, [id])

  usePolling(fetchData, 5000)

  const status = device ? deviceStatus(device.last_seen) : 'offline'
  const latest = {
    temperature: getSensorValue(readings, device?.id, 'temperature'),
    humidity: getSensorValue(readings, device?.id, 'humidity'),
    gas_ppm: getSensorValue(readings, device?.id, 'gas'),
    flame: getSensorValue(readings, device?.id, 'flame'),
  }
  if (!device) {
    return (
      <Box sx={{ textAlign: 'center', py: 8 }}>
        <Typography variant="h6" color="text.secondary">Cargando dispositivo...</Typography>
      </Box>
    )
  }

  return (
    <Box>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: 3 }}>
        <IconButton onClick={() => navigate('/')}>
          <ArrowBackIcon />
        </IconButton>
        <Box sx={{ flex: 1 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, flexWrap: 'wrap' }}>
            <MemoryIcon sx={{ color: '#00e5ff', fontSize: 28 }} />
            <Typography variant="h5" fontWeight={700}>
              {device.name || device.device_id}
            </Typography>
            <StatusChip status={status} label={status === 'online' ? 'Online' : 'Offline'} />
          </Box>
          <Box sx={{ display: 'flex', gap: 2, mt: 0.5, flexWrap: 'wrap' }}>
            {device.last_seen && (
              <Typography variant="caption" color="text.secondary">
                Última conexión: {formatTimestamp(device.last_seen)}
              </Typography>
            )}
            <Typography variant="caption" color="text.secondary">
              IP: {device.ip_address || '—'}
            </Typography>
            <Typography variant="caption" color="text.secondary">
              MAC: {device.mac_address || '—'}
            </Typography>
            <Typography variant="caption" color="text.secondary">
              ID: {device.device_id}
            </Typography>
          </Box>
        </Box>
      </Box>

      <Grid container spacing={2} sx={{ mb: 3 }}>
        {[
          { label: 'Temperatura', value: latest.temperature, unit: '°C', max: 50, icon: DeviceThermostatIcon, sensor: 'temperature' },
          { label: 'Humedad', value: latest.humidity, unit: '%', max: 100, icon: WaterDropIcon, sensor: null },
          { label: 'Gas', value: latest.gas_ppm, unit: 'ppm', max: 2000, icon: WhatshotIcon, sensor: 'gas' },
          { label: 'Flama', value: latest.flame, unit: 'ADC', max: 2000, icon: AirIcon, sensor: 'flame' },
        ].map(({ label, value, unit, max, icon: Icon, sensor }) => {
          const st = sensorThresholdStatus(sensor, value)
          return (
            <Grid item xs={6} sm={3} key={label}>
              <SensorGauge label={label} value={value} unit={unit} max={max} icon={Icon} />
              {st && (
                <Box
                  sx={{
                    mt: 0.5,
                    mx: 'auto',
                    width: 'fit-content',
                    bgcolor: '#111827',
                    border: '1px solid #1e293b',
                    borderRadius: 1.5,
                    px: 1.5,
                    py: 0.3,
                    textAlign: 'center',
                  }}
                >
                  <Typography variant="caption" sx={{ color: st.color, fontWeight: 600, fontSize: '0.7rem' }}>
                    {st.label}
                  </Typography>
                </Box>
              )}
            </Grid>
          )
        })}
      </Grid>



      <Grid container spacing={2} sx={{ mb: 3 }}>
        <Grid item xs={12} md={4}>
          <SensorChart
            title="Temperatura"
            dataKey="temperature"
            color="#ff6f00"
            data={readingsForChart(readings, 'temperature')}
            units="°C"
          />
        </Grid>
        <Grid item xs={12} md={4}>
          <SensorChart
            title="Humedad"
            dataKey="humidity"
            color="#00e5ff"
            data={readingsForChart(readings, 'humidity')}
            units="%"
          />
        </Grid>
        <Grid item xs={12} md={4}>
          <SensorChart
            title="Gas"
            dataKey="gas_ppm"
            color="#ff1744"
            data={readingsForChart(readings, 'gas_ppm')}
            units="ppm"
          />
        </Grid>
        <Grid item xs={12}>
          <DeviceActions deviceId={id} />
        </Grid>
      </Grid>

    </Box>
  )
}
