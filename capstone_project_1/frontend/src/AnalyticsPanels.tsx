import { useEffect, useState } from 'react'
import { type ApiClient } from './api'
import { fetchAnalytics, type DeviceAnalytics, type DeviceTypeCounts } from './analytics'

const timestampFormat = new Intl.DateTimeFormat(undefined, {
  month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit', timeZoneName: 'short',
})

function DeviceBar({ group }: { group: DeviceTypeCounts }) {
  const total = group.online_count + group.offline_count
  const onlinePercent = total ? group.online_count / total * 100 : 0
  const offlinePercent = total ? group.offline_count / total * 100 : 0

  return (
    <li className="device-bar">
      <div className="bar-heading">
        <span>{group.device_type}</span>
        <span>{total}</span>
      </div>
      <div className="bar-track" aria-hidden="true">
        <span className="bar-online" style={{ width: `${onlinePercent}%` }} />
        <span className="bar-offline" style={{ width: `${offlinePercent}%` }} />
      </div>
      <div className="bar-legend">
        <span className="legend-online">{group.online_count} online</span>
        <span className="legend-offline">{group.offline_count} offline</span>
      </div>
    </li>
  )
}

function AlertAnalytics({ data }: { data: DeviceAnalytics }) {
  return (
    <section className="analytics-panel" aria-labelledby="alert-analytics-title">
      <h2 id="alert-analytics-title">Alert Analytics</h2>
      <dl className="alert-metrics">
        <div><dt>Total Alerts</dt><dd>{data.total_alerts}</dd></div>
        <div><dt>Devices with Repeated Alerts</dt><dd>{data.repeated_alert_devices.length}</dd></div>
      </dl>

      <h3 id="repeated-alerts-title">Repeated-Alert Devices</h3>
      {data.repeated_alert_devices.length ? (
        <div className="table-scroll repeated-table" role="region" aria-labelledby="repeated-alerts-title" tabIndex={0}>
          <table>
            <thead>
              <tr><th scope="col">Device ID</th><th scope="col">Device name</th><th scope="col">Alerts</th></tr>
            </thead>
            <tbody>
              {data.repeated_alert_devices.map((device) => (
                <tr key={device.device_id}>
                  <td><code>{device.device_id}</code></td>
                  <th scope="row">{device.device_name}</th>
                  <td>{device.alert_count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : <p className="analytics-note">No devices have repeated alerts.</p>}

      <h3>Latest Alerts</h3>
      {data.latest_alerts.length ? (
        <ul className="latest-alerts">
          {data.latest_alerts.map((alert) => (
            <li className="latest-alert" key={alert.alert_id}>
              <div className="alert-heading">
                <strong>{alert.device_name ?? alert.device_id}</strong>
                <time dateTime={alert.timestamp} title={alert.timestamp}>
                  {timestampFormat.format(new Date(alert.timestamp))}
                </time>
              </div>
              <p>{alert.message}</p>
              {alert.device_name !== null && <code>{alert.device_id}</code>}
            </li>
          ))}
        </ul>
      ) : <p className="analytics-note">No alerts recorded yet.</p>}
    </section>
  )
}

type AnalyticsResult = { revision: number; retry: number; data: DeviceAnalytics | null }

export function AnalyticsPanels({ api, revision }: { api: ApiClient; revision: number }) {
  const [retry, setRetry] = useState(0)
  const [result, setResult] = useState<AnalyticsResult>()

  useEffect(() => {
    const controller = new AbortController()
    fetchAnalytics(api, controller.signal).then(
      (data) => { if (!controller.signal.aborted) setResult({ revision, retry, data }) },
      () => { if (!controller.signal.aborted) setResult({ revision, retry, data: null }) },
    )
    return () => controller.abort()
  }, [api, revision, retry])

  const current = result?.revision === revision && result.retry === retry ? result : undefined
  if (!current || !current.data) {
    return (
      <section className="analytics-panel analytics-feedback" aria-labelledby="analytics-state-title">
        <h2 id="analytics-state-title">Device and Alert Analytics</h2>
        {current ? (
          <div>
            <p role="alert">Couldn’t load analytics. Check that the NetPulse API is running.</p>
            <button type="button" className="secondary-button" onClick={() => setRetry((value) => value + 1)}>
              Retry analytics
            </button>
          </div>
        ) : <p role="status">Loading analytics…</p>}
      </section>
    )
  }

  return (
    <div className="analytics-grid">
      <section className="analytics-panel" aria-labelledby="device-analytics-title">
        <h2 id="device-analytics-title">Device Analytics</h2>
        {current.data.total_devices ? (
          <ul className="distribution">
            {current.data.devices_by_type.map((group) => <DeviceBar group={group} key={group.device_type} />)}
          </ul>
        ) : <p className="analytics-note">No devices registered yet.</p>}
      </section>
      <AlertAnalytics data={current.data} />
    </div>
  )
}
