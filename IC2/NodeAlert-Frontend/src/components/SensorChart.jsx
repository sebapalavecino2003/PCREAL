import { Card, CardContent, Typography, Box } from '@mui/material'
import {
  LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid,
} from 'recharts'

export default function SensorChart({ title, dataKey, color, data, units }) {
  return (
    <Card>
      <CardContent>
        <Typography variant="h6" sx={{ mb: 2 }}>{title}</Typography>
        <ResponsiveContainer width="100%" height={250}>
          <LineChart data={data || []}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis
              dataKey="timestamp"
              tick={{ fontSize: 11, fill: '#94a3b8' }}
              tickFormatter={(ts) => {
                if (!ts) return ''
                return new Date(ts).toLocaleTimeString('es-ES', { hour: '2-digit', minute: '2-digit' })
              }}
              stroke="#334155"
            />
            <YAxis tick={{ fontSize: 11, fill: '#94a3b8' }} stroke="#334155" unit={units ? ` ${units}` : ''} />
            <Tooltip
              contentStyle={{
                background: '#111827',
                border: '1px solid #1e293b',
                borderRadius: 8,
                color: '#e0e6ed',
              }}
              labelFormatter={(ts) => ts ? new Date(ts).toLocaleString('es-ES') : ''}
                formatter={(val) => [`${Number(val).toFixed(1)} ${units || ''}`, title]}
            />
            <Line
              type="monotone"
              dataKey={dataKey}
              stroke={color}
              strokeWidth={2}
              dot={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </CardContent>
    </Card>
  )
}
