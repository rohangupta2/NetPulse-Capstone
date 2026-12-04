import { ApiError, type ApiRequest } from './api'
import { DEVICE_TYPES, type Device } from './devices'

type StatusCounts = { online: number; offline: number }
export type DeviceTypeCounts = StatusCounts & { device_type: Device['device_type']; total: number }
export type DeviceAlertCount = {
  device_id: string
  device_name: string
  device_type: Device['device_type']
  alert_count: number
}
export type LatestAlert = {
  alert_id: number
  device_id: string
  device_name: string | null
  message: string
  timestamp: string
}
export type DeviceAnalytics = {
  total_devices: number
  online_count: number
  offline_count: number
  counts_by_status: StatusCounts
  counts_by_type: DeviceTypeCounts[]
  total_alerts: number
  alert_counts_by_device: DeviceAlertCount[]
  repeated_alert_devices: DeviceAlertCount[]
  latest_alerts: LatestAlert[]
}

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null
const isCount = (value: unknown): value is number =>
  typeof value === 'number' && Number.isSafeInteger(value) && value >= 0
const isDeviceType = (value: unknown) => DEVICE_TYPES.some((type) => value === type)

function isStatusCounts(value: unknown): value is StatusCounts {
  return isRecord(value) && isCount(value.online) && isCount(value.offline)
}

function isTypeCounts(value: unknown): value is DeviceTypeCounts {
  return isRecord(value) && isDeviceType(value.device_type) && isCount(value.total) && isStatusCounts(value)
}

function isAlertCount(value: unknown): value is DeviceAlertCount {
  return isRecord(value) && typeof value.device_id === 'string' && typeof value.device_name === 'string' &&
    isDeviceType(value.device_type) && isCount(value.alert_count)
}

function isLatestAlert(value: unknown): value is LatestAlert {
  return isRecord(value) && isCount(value.alert_id) && typeof value.device_id === 'string' &&
    (typeof value.device_name === 'string' || value.device_name === null) &&
    typeof value.message === 'string' && typeof value.timestamp === 'string' &&
    Number.isFinite(Date.parse(value.timestamp))
}

function isAnalytics(value: unknown): value is DeviceAnalytics {
  return isRecord(value) &&
    isCount(value.total_devices) && isCount(value.online_count) && isCount(value.offline_count) &&
    isStatusCounts(value.counts_by_status) && isCount(value.total_alerts) &&
    Array.isArray(value.counts_by_type) && value.counts_by_type.every(isTypeCounts) &&
    Array.isArray(value.alert_counts_by_device) && value.alert_counts_by_device.every(isAlertCount) &&
    Array.isArray(value.repeated_alert_devices) && value.repeated_alert_devices.every(isAlertCount) &&
    Array.isArray(value.latest_alerts) && value.latest_alerts.every(isLatestAlert)
}

export async function fetchAnalytics(request: ApiRequest, signal: AbortSignal): Promise<DeviceAnalytics> {
  const response = await request('/analytics/devices', { signal })
  if (!response.ok) throw new ApiError(response, 'Couldn’t load analytics.')
  const result: unknown = await response.json()
  if (!isAnalytics(result)) throw new Error('Unexpected analytics response')
  return result
}
