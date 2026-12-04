import { fetchJson, type ApiClient } from './api'
import { isDeviceType, type Device, type DeviceSummary } from './devices'

export type DeviceTypeCounts = {
  device_type: Device['device_type']
  online_count: number
  offline_count: number
}

export type DeviceAlertCount = {
  device_id: string
  device_name: string
  alert_count: number
}

export type LatestAlert = {
  alert_id: number
  device_id: string
  device_name: string | null
  message: string
  timestamp: string
}

export type DeviceAnalytics = DeviceSummary & {
  devices_by_type: DeviceTypeCounts[]
  total_alerts: number
  alerts_by_device: DeviceAlertCount[]
  repeated_alert_devices: DeviceAlertCount[]
  latest_alerts: LatestAlert[]
}

function record(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null
}

function count(value: unknown): value is number {
  return typeof value === 'number' && Number.isSafeInteger(value) && value >= 0
}

function typeCounts(value: unknown): value is DeviceTypeCounts {
  return record(value) && typeof value.device_type === 'string' && isDeviceType(value.device_type)
    && count(value.online_count) && count(value.offline_count)
}

function alertCount(value: unknown): value is DeviceAlertCount {
  return record(value) && typeof value.device_id === 'string' && typeof value.device_name === 'string'
    && count(value.alert_count)
}

function latestAlert(value: unknown): value is LatestAlert {
  return record(value) && count(value.alert_id) && typeof value.device_id === 'string'
    && (typeof value.device_name === 'string' || value.device_name === null)
    && typeof value.message === 'string' && typeof value.timestamp === 'string'
    && Number.isFinite(Date.parse(value.timestamp))
}

function isAnalytics(value: unknown): value is DeviceAnalytics {
  return record(value)
    && count(value.total_devices) && count(value.online_count) && count(value.offline_count)
    && count(value.total_alerts)
    && Array.isArray(value.devices_by_type) && value.devices_by_type.every(typeCounts)
    && Array.isArray(value.alerts_by_device) && value.alerts_by_device.every(alertCount)
    && Array.isArray(value.repeated_alert_devices) && value.repeated_alert_devices.every(alertCount)
    && Array.isArray(value.latest_alerts) && value.latest_alerts.every(latestAlert)
}

export async function fetchAnalytics(api: ApiClient, signal: AbortSignal): Promise<DeviceAnalytics> {
  const response = await fetchJson(api, '/analytics/devices', signal)
  if (!isAnalytics(response)) throw new Error('Invalid device analytics response')
  return response
}
