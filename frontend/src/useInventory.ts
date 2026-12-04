import { useEffect, useState } from 'react'
import { fetchDevices, type Device } from './devices'

type Inventory =
  | { kind: 'loading' }
  | { kind: 'error' }
  | { kind: 'ready'; devices: Device[] }

type Result = { query: string; version: number; inventory: Inventory }

export function useInventory(query: string | null, version: number): Inventory {
  const [result, setResult] = useState<Result>()

  useEffect(() => {
    if (query === null) return
    const controller = new AbortController()
    const save = (inventory: Inventory) => {
      if (!controller.signal.aborted) setResult({ query, version, inventory })
    }
    fetchDevices(controller.signal, query).then(
      (devices) => save({ kind: 'ready', devices }),
      () => save({ kind: 'error' }),
    )
    return () => controller.abort()
  }, [query, version])

  return result && result.query === query && result.version === version
    ? result.inventory
    : { kind: 'loading' }
}
