import { useState } from 'react'
import { AddDeviceDialog } from './AddDeviceDialog'
import { AnalyticsPanels } from './AnalyticsPanels'
import { type Device } from './devices'
import { useInventory } from './useInventory'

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
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('')
  const [deviceType, setDeviceType] = useState('')
  const [version, setVersion] = useState(0)
  const [analyticsVersion, setAnalyticsVersion] = useState(0)
  const [showForm, setShowForm] = useState(false)
  const [registered, setRegistered] = useState<Device>()

  const parameters = new URLSearchParams()
  if (search.trim()) parameters.set('search', search.trim())
  if (status) parameters.set('status', status)
  if (deviceType) parameters.set('device_type', deviceType)
  const query = parameters.toString()
  const fleet = useInventory('', version)
  const matches = useInventory(query || null, version)
  const inventory = query ? matches : fleet

  const fullInventory = fleet.kind === 'ready' ? fleet.devices : null
  const devices = inventory.kind === 'ready' ? inventory.devices : null
  const online = fullInventory?.filter((device) => device.status === 'online').length
  const offline = fullInventory?.filter((device) => device.status === 'offline').length

  function reload() {
    setVersion((previous) => previous + 1)
  }

  function clearFilters() {
    setSearch('')
    setStatus('')
    setDeviceType('')
    reload()
  }

  function deviceRegistered(device: Device) {
    setRegistered(device)
    setShowForm(false)
    reload()
    setAnalyticsVersion((previous) => previous + 1)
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
        <div className="dashboard-heading">
          <div>
            <h1>Device inventory</h1>
            <p className="subtitle">View registered network devices and their current status.</p>
          </div>
          <button className="primary-button" type="button" onClick={() => { setRegistered(undefined); setShowForm(true) }}>
            <span aria-hidden="true">+</span> Add Device
          </button>
        </div>

        <dl className="metrics" aria-label="Device summary">
          <div className="metric metric-total">
            <dt><span aria-hidden="true" className="dot" />Total Devices</dt>
            <dd>{fullInventory?.length ?? '—'}</dd>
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

        {registered && (
          <p className="success-message" role="status">
            <strong>{registered.name}</strong> was added.
          </p>
        )}
        {query && fleet.kind === 'error' && inventory.kind !== 'error' && (
          <div className="summary-error">
            <span role="alert">Couldn’t load the full inventory counts.</span>
            <button className="secondary-button" type="button" onClick={reload}>Try again</button>
          </div>
        )}

        <AnalyticsPanels version={analyticsVersion} />

        <section className="inventory" aria-labelledby="inventory-heading">
          <div className="inventory-heading">
            <h2 id="inventory-heading">Registered devices</h2>
            {devices && <span className="result-count">{devices.length} {devices.length === 1 ? 'device' : 'devices'}</span>}
          </div>
          <div className="inventory-filters" role="group" aria-label="Inventory filters">
            <label>
              Search
              <input type="search" placeholder="Search by device name" value={search} onChange={(event) => setSearch(event.target.value)} />
            </label>
            <label>
              Status
              <select value={status} onChange={(event) => setStatus(event.target.value)}>
                <option value="">All</option>
                <option value="online">Online</option>
                <option value="offline">Offline</option>
              </select>
            </label>
            <label>
              Device Type
              <select value={deviceType} onChange={(event) => setDeviceType(event.target.value)}>
                <option value="">All</option>
                <option value="router">Router</option>
                <option value="switch">Switch</option>
                <option value="server">Server</option>
              </select>
            </label>
            <button className="secondary-button" type="button" disabled={!search && !status && !deviceType} onClick={clearFilters}>
              Clear Filters
            </button>
          </div>
          {inventory.kind === 'loading' && (
            <p className="panel-state" role="status">Loading devices…</p>
          )}
          {inventory.kind === 'error' && (
            <div className="panel-state">
              <p role="alert"><strong>Couldn’t load devices.</strong> Check that the NetPulse API is running.</p>
              <button onClick={reload} type="button">Try again</button>
            </div>
          )}
          {devices?.length === 0 && (
            <p className="panel-state" role="status">
              {query ? 'No devices match these filters.' : 'No devices registered yet.'}
            </p>
          )}
          {devices && devices.length > 0 && <InventoryTable devices={devices} />}
        </section>
      </main>
      {showForm && <AddDeviceDialog onDismiss={() => setShowForm(false)} onRegistered={deviceRegistered} />}
    </>
  )
}
