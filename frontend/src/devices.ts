export type Device = {
  device_id: string
  name: string
  device_type: 'router' | 'switch' | 'server'
  ip_address: string
  status: 'online' | 'offline'
}

export type NewDevice = Omit<Device, 'status'>
export type RegistrationField = keyof NewDevice
export const DEVICE_TYPES = ['router', 'switch', 'server'] as const satisfies readonly Device['device_type'][]
const REGISTRATION_FIELDS: readonly RegistrationField[] = ['device_id', 'name', 'device_type', 'ip_address']

export class RegistrationError extends Error {
  constructor(
    message: string,
    public readonly fields: Partial<Record<RegistrationField, string>> = {},
  ) {
    super(message)
  }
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

export async function fetchDevices(signal: AbortSignal, query = ''): Promise<Device[]> {
  const response = await fetch(query ? `/devices?${query}` : '/devices', {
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

function validationFields(payload: unknown): Partial<Record<RegistrationField, string>> {
  const fields: Partial<Record<RegistrationField, string>> = {}
  if (typeof payload !== 'object' || payload === null || !('detail' in payload)) return fields
  if (!Array.isArray(payload.detail)) return fields

  for (const issue of payload.detail as unknown[]) {
    if (typeof issue !== 'object' || issue === null || !('loc' in issue) || !('msg' in issue)) continue
    const { loc, msg } = issue
    if (!Array.isArray(loc) || loc[0] !== 'body' || typeof msg !== 'string') continue
    const field = REGISTRATION_FIELDS.find((key) => key === loc[1])
    if (field) fields[field] = msg.replace(/^Value error, /, '')
  }
  return fields
}

export async function registerDevice(device: NewDevice): Promise<Device> {
  let response: Response
  try {
    response = await fetch('/devices', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify(device),
    })
  } catch {
    throw new RegistrationError('Couldn’t reach the NetPulse API. Try again.')
  }

  if (response.status === 409) {
    throw new RegistrationError('This device ID is already registered.', {
      device_id: 'Enter a unique device ID.',
    })
  }
  if (response.status === 422) {
    const payload: unknown = await response.json().catch(() => null)
    throw new RegistrationError('Check the device details and try again.', validationFields(payload))
  }
  if (!response.ok) throw new RegistrationError('Couldn’t save the device. Try again.')

  const payload: unknown = await response.json().catch(() => null)
  if (!isDevice(payload)) {
    throw new RegistrationError('The response couldn’t be read. Check the inventory before trying again.')
  }
  return payload
}
