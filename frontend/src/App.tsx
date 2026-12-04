import { useEffect, useState } from 'react'
import { fetchDevices, type Device } from './devices'

type Inventory =
  | { kind: 'loading' }
  | { kind: 'error' }
  | { kind: 'ready'; devices: Device[] }

function InventoryTable({ devices }: { devices: Device[] }) {
  return (
    <div className="table-scroll" role="region" aria-label="Registered devices table" tabIndex={0}>
      <table>
        <thead>
          <tr>
            <th scope="col">Name</th>
            <th scope="col">Device ID</th>
            <th scope="col">Type</th>
            <th scope="col">IP address</th>
            <th scope="col">Status</th>
          </tr>
        </thead>
        <tbody>
          {devices.map((device) => (
            <tr key={device.device_id}>
              <th scope="row">{device.name}</th>
              <td><code>{device.device_id}</code></td>
              <td className="capitalize">{device.device_type}</td>
              <td><code>{device.ip_address}</code></td>
              <td>
                <span className={`status status-${device.status}`}>
                  <span aria-hidden="true" className="dot" />
                  {device.status}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export function App() {
  const [inventory, setInventory] = useState<Inventory>({ kind: 'loading' })
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    fetchDevices(controller.signal).then(
      (devices) => {
        if (!controller.signal.aborted) setInventory({ kind: 'ready', devices })
      },
      () => {
        if (!controller.signal.aborted) setInventory({ kind: 'error' })
      },
    )
    return () => controller.abort()
  }, [attempt])

  const devices = inventory.kind === 'ready' ? inventory.devices : null
  const online = devices?.filter((device) => device.status === 'online').length
  const offline = devices?.filter((device) => device.status === 'offline').length

  function retry() {
    setInventory({ kind: 'loading' })
    setAttempt((previous) => previous + 1)
  }

  return (
    <>
      <header className="site-header">
        <div className="shell brand">
          <span className="brand-mark" aria-hidden="true"><i /><i /><i /></span>
          NetPulse
        </div>
      </header>

      <main className="shell dashboard">
        <h1>Device inventory</h1>
        <p className="subtitle">View registered network devices and their current status.</p>

        <dl className="metrics" aria-label="Device summary">
          <div className="metric metric-total">
            <dt><span aria-hidden="true" className="dot" />Total Devices</dt>
            <dd>{devices?.length ?? '—'}</dd>
          </div>
          <div className="metric metric-online">
            <dt><span aria-hidden="true" className="dot" />Online Devices</dt>
            <dd>{online ?? '—'}</dd>
          </div>
          <div className="metric metric-offline">
            <dt><span aria-hidden="true" className="dot" />Offline Devices</dt>
            <dd>{offline ?? '—'}</dd>
          </div>
        </dl>

        <section className="inventory" aria-labelledby="inventory-heading" aria-busy={inventory.kind === 'loading'}>
          <div className="inventory-heading">
            <h2 id="inventory-heading">Registered devices</h2>
          </div>
          {inventory.kind === 'loading' && (
            <p className="panel-state" role="status">Loading devices…</p>
          )}
          {inventory.kind === 'error' && (
            <div className="panel-state">
              <p role="alert"><strong>Couldn’t load devices.</strong> Check that the NetPulse API is running.</p>
              <button onClick={retry} type="button">Try again</button>
            </div>
          )}
          {devices?.length === 0 && (
            <p className="panel-state" role="status">No devices registered yet.</p>
          )}
          {devices && devices.length > 0 && <InventoryTable devices={devices} />}
        </section>
      </main>
    </>
  )
}
