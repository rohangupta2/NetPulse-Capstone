export type Device = {
  device_id: string
  name: string
  device_type: 'router' | 'switch' | 'server'
  ip_address: string
  status: 'online' | 'offline'
}

function isDevice(value: unknown): value is Device {
  if (typeof value !== 'object' || value === null) return false
  const row = value as Record<string, unknown>
  return (
    typeof row.device_id === 'string' &&
    typeof row.name === 'string' &&
    (row.device_type === 'router' || row.device_type === 'switch' || row.device_type === 'server') &&
    typeof row.ip_address === 'string' &&
    (row.status === 'online' || row.status === 'offline')
  )
}

export async function fetchDevices(signal: AbortSignal): Promise<Device[]> {
  const response = await fetch('/devices', {
    signal,
    headers: { Accept: 'application/json' },
  })
  if (!response.ok) throw new Error('Device inventory request failed')

  const payload: unknown = await response.json()
  if (!Array.isArray(payload) || !payload.every(isDevice)) {
    throw new Error('Unexpected device inventory response')
  }
  return payload
}
