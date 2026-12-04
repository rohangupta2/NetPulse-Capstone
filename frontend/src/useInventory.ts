import { useEffect, useState } from 'react'
import { ApiError, type ApiRequest } from './api'
import { fetchDevices, type Device } from './devices'

type Inventory =
  | { kind: 'loading' }
  | { kind: 'error'; message: string }
  | { kind: 'ready'; devices: Device[] }

type Result = { query: string; version: number; inventory: Inventory }

export function useInventory(request: ApiRequest, query: string | null, version: number): Inventory {
  const [result, setResult] = useState<Result>()

  useEffect(() => {
    if (query === null) return
    const controller = new AbortController()
    const save = (inventory: Inventory) => {
      if (!controller.signal.aborted) setResult({ query, version, inventory })
    }
    fetchDevices(request, controller.signal, query).then(
      (devices) => save({ kind: 'ready', devices }),
      (error) => save({ kind: 'error', message: error instanceof ApiError
        ? error.message : 'Couldn’t load devices. Check that the NetPulse API is running.' }),
    )
    return () => controller.abort()
  }, [request, query, version])

  return result && result.query === query && result.version === version
    ? result.inventory
    : { kind: 'loading' }
}
