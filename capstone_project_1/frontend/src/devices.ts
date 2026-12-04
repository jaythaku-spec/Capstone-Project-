import { ApiError, fetchJson, type ApiClient } from './api'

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

export async function fetchDevices(api: ApiClient, query: string, signal: AbortSignal): Promise<Device[]> {
  const data = await fetchJson(api, query ? `/devices?${query}` : '/devices', signal)
  if (!Array.isArray(data) || !data.every(isDevice)) {
    throw new Error('Invalid device inventory response')
  }
  return data
}

function isCount(value: unknown): value is number {
  return typeof value === 'number' && Number.isSafeInteger(value) && value >= 0
}

export async function fetchDeviceSummary(api: ApiClient, signal: AbortSignal): Promise<DeviceSummary> {
  const data = await fetchJson(api, '/devices/summary', signal)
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

export async function registerDevice(api: ApiClient, device: DeviceRegistration): Promise<Device> {
  const response = await api('/devices', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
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

export async function updateDeviceStatus(
  api: ApiClient, deviceId: string, status: Device['status'],
): Promise<Device> {
  const response = await api(`/devices/${encodeURIComponent(deviceId)}/status`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ status }),
    signal: AbortSignal.timeout(15000),
  })
  if (response.status === 422) throw new ApiError(422, 'Choose a valid device status.')
  if (!response.ok) throw new ApiError(response.status, 'Couldn’t update the device status. Refresh and try again.')
  const data: unknown = await response.json()
  if (!isDevice(data) || data.device_id !== deviceId || data.status !== status) {
    throw new Error('Invalid status update response')
  }
  return data
}
