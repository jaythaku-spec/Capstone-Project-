export type Device = {
  device_id: string
  name: string
  device_type: 'router' | 'switch' | 'server'
  ip_address: string
  status: 'online' | 'offline'
}

function isDevice(value: unknown): value is Device {
  if (typeof value !== 'object' || value === null) return false

  const device = value as Record<string, unknown>
  return typeof device.device_id === 'string'
    && typeof device.name === 'string'
    && typeof device.ip_address === 'string'
    && (device.device_type === 'router' || device.device_type === 'switch' || device.device_type === 'server')
    && (device.status === 'online' || device.status === 'offline')
}

export async function fetchDevices(signal: AbortSignal): Promise<Device[]> {
  const response = await fetch('/devices', {
    signal,
    cache: 'no-store',
    headers: { Accept: 'application/json' },
  })
  if (!response.ok) throw new Error(`Device request failed with HTTP ${response.status}`)

  const data: unknown = await response.json()
  if (!Array.isArray(data) || !data.every(isDevice)) {
    throw new Error('Invalid device inventory response')
  }
  return data
}
