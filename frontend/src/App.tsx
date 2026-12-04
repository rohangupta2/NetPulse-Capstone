import { useState } from 'react'
import { AddDeviceDialog } from './AddDeviceDialog'
import { AnalyticsPanels } from './AnalyticsPanels'
import { useAuth, type AuthSession } from './AuthContext'
import { LoginPage } from './LoginPage'
import { ApiError } from './api'
import { updateDeviceStatus, type Device } from './devices'
import { useInventory } from './useInventory'

function InventoryTable({ devices, onStatusChange, updating }: {
  devices: Device[]
  onStatusChange?: (device: Device) => void
  updating: boolean
}) {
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
            {onStatusChange && <th scope="col">Change status</th>}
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
              {onStatusChange && (
                <td>
                  <button className="secondary-button status-action" type="button" disabled={updating}
                    aria-label={`Set ${device.name} ${device.status === 'online' ? 'offline' : 'online'}`}
                    onClick={() => onStatusChange(device)}>
                    {device.status === 'online' ? 'Set offline' : 'Set online'}
                  </button>
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function Dashboard({ session }: { session: AuthSession }) {
  const { user, request } = session
  const canWrite = user.role === 'admin'
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('')
  const [deviceType, setDeviceType] = useState('')
  const [version, setVersion] = useState(0)
  const [analyticsVersion, setAnalyticsVersion] = useState(0)
  const [showForm, setShowForm] = useState(false)
  const [notice, setNotice] = useState('')
  const [statusError, setStatusError] = useState('')
  const [updating, setUpdating] = useState(false)

  const parameters = new URLSearchParams()
  if (search.trim()) parameters.set('search', search.trim())
  if (status) parameters.set('status', status)
  if (deviceType) parameters.set('device_type', deviceType)
  const query = parameters.toString()
  const fleet = useInventory(request, '', version)
  const matches = useInventory(request, query || null, version)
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
    setNotice(`${device.name} was added.`)
    setShowForm(false)
    reload()
    setAnalyticsVersion((previous) => previous + 1)
  }

  async function changeStatus(device: Device) {
    setUpdating(true)
    setNotice('')
    setStatusError('')
    const nextStatus = device.status === 'online' ? 'offline' : 'online'
    try {
      await updateDeviceStatus(request, device, nextStatus)
      setNotice(`${device.name} is now ${nextStatus}.`)
      reload()
      setAnalyticsVersion((previous) => previous + 1)
    } catch (error) {
      if (error instanceof DOMException && error.name === 'AbortError') return
      setStatusError(error instanceof ApiError
        ? error.message : 'Couldn’t reach the NetPulse API. Try again.')
    } finally {
      setUpdating(false)
    }
  }

  return (
    <>
      <main className="shell dashboard">
        <div className="dashboard-heading">
          <div>
            <h1>Device inventory</h1>
            <p className="subtitle">{canWrite
              ? 'View registered network devices and their current status.'
              : 'Read-only access to registered devices, status and alerts.'}</p>
          </div>
          {canWrite && <button className="primary-button" type="button"
            onClick={() => { setNotice(''); setStatusError(''); setShowForm(true) }}>
            <span aria-hidden="true">+</span> Add Device
          </button>}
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

        {notice && <p className="success-message" role="status">{notice}</p>}
        {statusError && <p className="summary-error" role="alert">{statusError}</p>}
        {query && fleet.kind === 'error' && inventory.kind !== 'error' && (
          <div className="summary-error">
            <span role="alert">Couldn’t load the full inventory counts.</span>
            <button className="secondary-button" type="button" onClick={reload}>Try again</button>
          </div>
        )}

        <AnalyticsPanels request={request} version={analyticsVersion} />

        <section className="inventory" aria-labelledby="inventory-heading">
          <div className="inventory-heading">
            <h2 id="inventory-heading">Registered devices</h2>
            {devices && <span className="result-count">{devices.length} {devices.length === 1 ? 'device' : 'devices'}</span>}
          </div>
          <div className="inventory-filters" role="group" aria-label="Inventory filters">
            <label>
              Search
              <input type="search" placeholder="Search by device name" maxLength={120}
                value={search} onChange={(event) => setSearch(event.target.value)} />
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
              <p role="alert">{inventory.message}</p>
              <button onClick={reload} type="button">Try again</button>
            </div>
          )}
          {devices?.length === 0 && (
            <p className="panel-state" role="status">
              {query ? 'No devices match these filters.' : 'No devices registered yet.'}
            </p>
          )}
          {devices && devices.length > 0 && <InventoryTable devices={devices}
            onStatusChange={canWrite ? changeStatus : undefined} updating={updating} />}
        </section>
      </main>
      {canWrite && showForm && <AddDeviceDialog request={request}
        onDismiss={() => setShowForm(false)} onRegistered={deviceRegistered} />}
    </>
  )
}

export function App() {
  const { session, signOut } = useAuth()
  return (
    <>
      <header className="site-header">
        <div className="shell header-content">
          <div className="brand">
            <span className="brand-mark" aria-hidden="true"><i /><i /><i /></span>
            NetPulse
          </div>
          {session && <div className="session-controls">
            <span className="session-user">{session.user.username}</span>
            <span className="session-role">{session.user.role}</span>
            <button className="sign-out" type="button" onClick={signOut}>Log out</button>
          </div>}
        </div>
      </header>
      {session ? <Dashboard session={session} /> : <LoginPage />}
    </>
  )
}
