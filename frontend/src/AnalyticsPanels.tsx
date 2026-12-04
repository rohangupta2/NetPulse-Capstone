import { useEffect, useState } from 'react'
import { ApiError, type ApiRequest } from './api'
import { fetchAnalytics, type DeviceAnalytics } from './analytics'
import './analytics.css'

type AnalyticsResult =
  | { version: number; attempt: number; data: DeviceAnalytics }
  | { version: number; attempt: number; error: string }

const alertTime = new Intl.DateTimeFormat('en-GB', {
  dateStyle: 'medium', timeStyle: 'short', timeZone: 'UTC',
})

function DeviceAnalyticsPanel({ data }: { data: DeviceAnalytics }) {
  const scale = Math.max(1, ...data.counts_by_type.map((group) => group.total))

  return (
    <section className="analytics-panel" aria-labelledby="device-analytics-heading">
      <h2 id="device-analytics-heading">Device Analytics</h2>
      {data.total_devices === 0 ? (
        <p className="analytics-empty">No devices registered yet.</p>
      ) : (
        <ul className="device-distribution" aria-label="Device distribution by type">
          {data.counts_by_type.map((group) => (
            <li key={group.device_type}>
              <div className="bar-heading">
                <strong className="capitalize">{group.device_type}</strong>
                <span>{group.total} total</span>
              </div>
              <div className="analytics-bar" aria-hidden="true">
                <span className="bar-online" style={{ width: `${group.online / scale * 100}%` }} />
                <span className="bar-offline" style={{ width: `${group.offline / scale * 100}%` }} />
              </div>
              <div className="bar-counts">
                <span><i className="bar-online" aria-hidden="true" />{group.online} online</span>
                <span><i className="bar-offline" aria-hidden="true" />{group.offline} offline</span>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

function AlertAnalyticsPanel({ data }: { data: DeviceAnalytics }) {
  return (
    <section className="analytics-panel" aria-labelledby="alert-analytics-heading">
      <h2 id="alert-analytics-heading">Alert Analytics</h2>
      <dl className="alert-metrics">
        <div><dt>Total Alerts</dt><dd>{data.total_alerts}</dd></div>
        <div><dt>Devices with Repeated Alerts</dt><dd>{data.repeated_alert_devices.length}</dd></div>
      </dl>

      <h3 id="repeated-alerts-heading">Repeated Alert Devices</h3>
      {data.repeated_alert_devices.length === 0 ? (
        <p className="analytics-empty">No devices have repeated alerts.</p>
      ) : (
        <div className="alert-table-scroll" role="region" aria-labelledby="repeated-alerts-heading" tabIndex={0}>
          <table className="alert-table">
            <thead><tr><th scope="col">Device</th><th scope="col">Alerts</th></tr></thead>
            <tbody>
              {data.repeated_alert_devices.map((device) => (
                <tr key={device.device_id}>
                  <th scope="row">{device.device_name}<code>{device.device_id}</code></th>
                  <td>{device.alert_count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <h3 id="latest-alerts-heading">Latest Alerts</h3>
      {data.latest_alerts.length === 0 ? (
        <p className="analytics-empty">No alerts recorded yet.</p>
      ) : (
        <ul className="latest-alerts" aria-labelledby="latest-alerts-heading">
          {data.latest_alerts.map((alert) => (
            <li key={alert.alert_id}>
              <div className="latest-alert-heading">
                <strong>{alert.device_name ?? alert.device_id}</strong>
                <time dateTime={alert.timestamp}>{alertTime.format(new Date(alert.timestamp))} UTC</time>
              </div>
              <p>{alert.message}</p>
              {alert.device_name && <code>{alert.device_id}</code>}
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

export function AnalyticsPanels({ request, version }: { request: ApiRequest; version: number }) {
  const [attempt, setAttempt] = useState(0)
  const [result, setResult] = useState<AnalyticsResult>()

  useEffect(() => {
    const controller = new AbortController()
    fetchAnalytics(request, controller.signal).then(
      (data) => {
        if (!controller.signal.aborted) setResult({ version, attempt, data })
      },
      (error) => {
        if (!controller.signal.aborted) setResult({ version, attempt, error: error instanceof ApiError
          ? error.message : 'Couldn’t load analytics.' })
      },
    )
    return () => controller.abort()
  }, [request, version, attempt])

  if (!result || result.version !== version || result.attempt !== attempt) {
    return <p className="analytics-panel analytics-state" role="status">Loading analytics…</p>
  }
  if ('error' in result) {
    return (
      <div className="analytics-panel analytics-state analytics-error">
        <span role="alert">{result.error}</span>
        <button className="secondary-button" type="button" onClick={() => setAttempt((value) => value + 1)}>
          Retry analytics
        </button>
      </div>
    )
  }

  return (
    <div className="analytics-grid">
      <DeviceAnalyticsPanel data={result.data} />
      <AlertAnalyticsPanel data={result.data} />
    </div>
  )
}
