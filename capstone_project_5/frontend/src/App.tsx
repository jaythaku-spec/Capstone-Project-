import { useEffect, useState } from 'react'
import { fetchDevices, type Device } from './devices'

type Inventory =
  | { state: 'loading' }
  | { state: 'error' }
  | { state: 'ready'; devices: Device[] }

function DeviceTable({ devices }: { devices: Device[] }) {
  return (
    <div className="table-scroll" role="region" aria-label="Device inventory table" tabIndex={0}>
      <table>
        <caption className="visually-hidden">Registered NetPulse devices</caption>
        <thead>
          <tr>
            <th scope="col">Device ID</th>
            <th scope="col">Device name</th>
            <th scope="col">Type</th>
            <th scope="col">IP address</th>
            <th scope="col">Status</th>
          </tr>
        </thead>
        <tbody>
          {devices.map((device) => (
            <tr key={device.device_id}>
              <td><code>{device.device_id}</code></td>
              <th scope="row">{device.name}</th>
              <td><span className="device-type">{device.device_type}</span></td>
              <td><code>{device.ip_address}</code></td>
              <td><span className={`status status--${device.status}`}>{device.status}</span></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export function App() {
  const [inventory, setInventory] = useState<Inventory>({ state: 'loading' })
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    fetchDevices(controller.signal).then(
      (devices) => {
        if (!controller.signal.aborted) setInventory({ state: 'ready', devices })
      },
      () => {
        if (!controller.signal.aborted) setInventory({ state: 'error' })
      },
    )
    return () => controller.abort()
  }, [attempt])

  const devices = inventory.state === 'ready' ? inventory.devices : undefined
  const online = devices?.filter((device) => device.status === 'online').length
  const offline = devices?.filter((device) => device.status === 'offline').length
  const metrics = [
    { label: 'Total Devices', count: devices?.length, tone: 'total' },
    { label: 'Online Devices', count: online, tone: 'online' },
    { label: 'Offline Devices', count: offline, tone: 'offline' },
  ]

  return (
    <main className="dashboard">
      <header className="page-header">
        <span className="brand-mark" aria-hidden="true">NP</span>
        <div>
          <h1>NetPulse</h1>
          <p>Network monitoring dashboard</p>
        </div>
      </header>

      <dl className="metrics" aria-label="Device summary">
        {metrics.map(({ label, count, tone }) => (
          <div className={`metric metric--${tone}`} key={tone}>
            <dt>{label}</dt>
            <dd>{count ?? '—'}</dd>
          </div>
        ))}
      </dl>

      <section className="inventory" aria-labelledby="inventory-title">
        <header className="inventory-heading">
          <h2 id="inventory-title">Device Inventory</h2>
        </header>
        {inventory.state === 'loading' && (
          <p className="feedback" role="status">Loading devices…</p>
        )}
        {inventory.state === 'error' && (
          <div className="feedback">
            <p role="alert">Couldn’t load devices. Check that the NetPulse API is running.</p>
            <button type="button" onClick={() => {
              setInventory({ state: 'loading' })
              setAttempt((previous) => previous + 1)
            }}>Try again</button>
          </div>
        )}
        {devices?.length === 0 && <p className="feedback" role="status">No devices registered yet.</p>}
        {devices && devices.length > 0 && <DeviceTable devices={devices} />}
      </section>
    </main>
  )
}
