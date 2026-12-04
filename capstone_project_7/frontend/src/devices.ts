export type Device = {
  device_id: string
  name: string
  device_type: 'router' | 'switch' | 'server'
  ip_address: string
  status: 'online' | 'offline'
}

export type DeviceRegistration = Omit<Device, 'status'>
export type RegistrationField = keyof DeviceRegistration
export type RegistrationErrors = Partial<Record<RegistrationField, string>>

export type DeviceFilters = {
  search: string
  status: Device['status'] | ''
  device_type: Device['device_type'] | ''
}

export type DeviceSummary = {
  total_devices: number
  online_count: number
  offline_count: number
}

export const DEVICE_TYPES = ['router', 'switch', 'server'] as const
export const EMPTY_FILTERS: DeviceFilters = { search: '', status: '', device_type: '' }

const REGISTRATION_FIELDS: readonly unknown[] = ['device_id', 'name', 'device_type', 'ip_address']

export class RegistrationError extends Error {
  constructor(message: string, readonly fields: RegistrationErrors = {}) {
    super(message)
  }
}

export function isDeviceType(value: string): value is Device['device_type'] {
  return DEVICE_TYPES.some((type) => type === value)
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

export function deviceQuery({ search, status, device_type }: DeviceFilters): string {
  const params = new URLSearchParams()
  if (search.trim()) params.set('search', search.trim())
  if (status) params.set('status', status)
  if (device_type) params.set('device_type', device_type)
  return params.toString()
}

export async function fetchJson(path: string, signal: AbortSignal): Promise<unknown> {
  const response = await fetch(path, {
    signal,
    cache: 'no-store',
    headers: { Accept: 'application/json' },
  })
  if (!response.ok) throw new Error(`Device request failed with HTTP ${response.status}`)

  return response.json()
}

export async function fetchDevices(query: string, signal: AbortSignal): Promise<Device[]> {
  const data = await fetchJson(query ? `/devices?${query}` : '/devices', signal)
  if (!Array.isArray(data) || !data.every(isDevice)) {
    throw new Error('Invalid device inventory response')
  }
  return data
}

function isCount(value: unknown): value is number {
  return typeof value === 'number' && Number.isSafeInteger(value) && value >= 0
}

export async function fetchDeviceSummary(signal: AbortSignal): Promise<DeviceSummary> {
  const data = await fetchJson('/devices/summary', signal)
  if (data && typeof data === 'object') {
    const { total_devices, online_count, offline_count } = data as Record<string, unknown>
    if (isCount(total_devices) && isCount(online_count) && isCount(offline_count)
      && online_count + offline_count === total_devices) {
      return { total_devices, online_count, offline_count }
    }
  }
  throw new Error('Invalid device summary response')
}

function validationErrors(detail: unknown): RegistrationErrors {
  const errors: RegistrationErrors = {}
  if (!Array.isArray(detail)) return errors

  for (const issue of detail) {
    if (!issue || !Array.isArray(issue.loc) || issue.loc[0] !== 'body'
      || !REGISTRATION_FIELDS.includes(issue.loc[1]) || typeof issue.msg !== 'string') continue
    errors[issue.loc[1] as RegistrationField] = issue.msg
  }
  return errors
}

export async function registerDevice(device: DeviceRegistration): Promise<Device> {
  const response = await fetch('/devices', {
    method: 'POST',
    headers: { Accept: 'application/json', 'Content-Type': 'application/json' },
    body: JSON.stringify(device),
    signal: AbortSignal.timeout(15000),
  })

  if (response.status === 409 || response.status === 422) {
    const payload: { detail?: unknown } | null = await response.json().catch(() => null)
    const detail = payload?.detail
    if (response.status === 409) {
      throw new RegistrationError(typeof detail === 'string' ? detail : 'This device ID already exists.')
    }
    throw new RegistrationError('Check the registration fields and try again.', validationErrors(detail))
  }
  if (!response.ok) throw new RegistrationError('The API could not register the device. Try again.')

  const data: unknown = await response.json()
  if (!isDevice(data)) throw new Error('Invalid registration response')
  return data
}
