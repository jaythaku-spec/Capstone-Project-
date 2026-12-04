import { useEffect, useState } from 'react'
import { AddDeviceDialog } from './AddDeviceDialog'
import { AnalyticsPanels } from './AnalyticsPanels'
import {
  DEVICE_TYPES, EMPTY_FILTERS, deviceQuery, fetchDevices, fetchDeviceSummary, isDeviceType,
  type Device, type DeviceFilters, type DeviceSummary,
} from './devices'

type Inventory = { query: string; revision: number } & (
  | { state: 'error' }
  | { state: 'ready'; devices: Device[] }
)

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
  const [filters, setFilters] = useState<DeviceFilters>(EMPTY_FILTERS)
  const [inventoryResult, setInventory] = useState<Inventory>()
  const [summary, setSummary] = useState<DeviceSummary | null>()
  const [revision, setRevision] = useState(0)
  const [showAddDevice, setShowAddDevice] = useState(false)
  const [success, setSuccess] = useState('')
  const query = deviceQuery(filters)
  const hasFilterInput = Boolean(filters.search || filters.status || filters.device_type)

  useEffect(() => {
    const controller = new AbortController()
    const timer = window.setTimeout(() => {
      fetchDevices(query, controller.signal).then(
        (devices) => {
          if (!controller.signal.aborted) setInventory({ query, revision, state: 'ready', devices })
        },
        () => {
          if (!controller.signal.aborted) setInventory({ query, revision, state: 'error' })
        },
      )
    }, query.includes('search=') ? 200 : 0)
    return () => {
      window.clearTimeout(timer)
      controller.abort()
    }
  }, [query, revision])

  useEffect(() => {
    const controller = new AbortController()
    fetchDeviceSummary(controller.signal).then(
      (devices) => {
        if (!controller.signal.aborted) setSummary(devices)
      },
      () => {
        if (!controller.signal.aborted) setSummary(null)
      },
    )
    return () => controller.abort()
  }, [revision])

  function refresh() {
    setRevision((previous) => previous + 1)
  }

  const inventory = inventoryResult?.query === query && inventoryResult.revision === revision
    ? inventoryResult : undefined
  const devices = inventory?.state === 'ready' ? inventory.devices : undefined
  const metrics = [
    { label: 'Total Devices', count: summary?.total_devices, tone: 'total' },
    { label: 'Online Devices', count: summary?.online_count, tone: 'online' },
    { label: 'Offline Devices', count: summary?.offline_count, tone: 'offline' },
  ]

  return (
    <main className="dashboard">
      <header className="page-header">
        <div className="brand">
          <span className="brand-mark" aria-hidden="true">NP</span>
          <div>
            <h1>NetPulse</h1>
            <p>Network monitoring dashboard</p>
          </div>
        </div>
        <button type="button" className="add-button" onClick={() => {
          setSuccess('')
          setShowAddDevice(true)
        }}><span aria-hidden="true">+</span> Add Device</button>
      </header>

      <dl className="metrics" aria-label="Device summary">
        {metrics.map(({ label, count, tone }) => (
          <div className={`metric metric--${tone}`} key={tone}>
            <dt>{label}</dt>
            <dd>{count ?? '—'}</dd>
          </div>
        ))}
      </dl>
      {summary === null && (
        <div className="summary-error">
          <p role="alert">Couldn’t load the device totals.</p>
          <button type="button" className="secondary-button" onClick={refresh}>Retry totals</button>
        </div>
      )}

      {success && <p className="registration-success" role="status">{success}</p>}

      <AnalyticsPanels revision={revision} />

      <section className="inventory" aria-labelledby="inventory-title">
        <header className="inventory-heading">
          <h2 id="inventory-title">Device Inventory</h2>
          {query && devices && devices.length > 0 && (
            <span className="match-count" role="status">
              {devices.length} {devices.length === 1 ? 'match' : 'matches'}
            </span>
          )}
        </header>

        <div className="inventory-controls" role="group" aria-label="Inventory filters">
          <div className="field search-field">
            <label htmlFor="inventory-search">Search</label>
            <input
              type="search" id="inventory-search" value={filters.search}
              placeholder="Search by name, ID, or IP address"
              onChange={(event) => {
                const search = event.currentTarget.value
                setFilters((previous) => ({ ...previous, search }))
              }}
            />
          </div>
          <div className="field">
            <label htmlFor="inventory-status">Status</label>
            <select id="inventory-status" value={filters.status} onChange={(event) => {
              const value = event.currentTarget.value
              const status = value === 'online' || value === 'offline' ? value : ''
              setFilters((previous) => ({ ...previous, status }))
            }}>
              <option value="">All</option>
              <option value="online">Online</option>
              <option value="offline">Offline</option>
            </select>
          </div>
          <div className="field">
            <label htmlFor="inventory-type">Device Type</label>
            <select id="inventory-type" value={filters.device_type} onChange={(event) => {
              const value = event.currentTarget.value
              const device_type = isDeviceType(value) ? value : ''
              setFilters((previous) => ({ ...previous, device_type }))
            }}>
              <option value="">All</option>
              {DEVICE_TYPES.map((type) => <option key={type} value={type}>{type}</option>)}
            </select>
          </div>
          <button
            type="button" className="secondary-button" disabled={!hasFilterInput}
            onClick={() => setFilters(EMPTY_FILTERS)}
          >Clear Filters</button>
        </div>

        {!inventory && (
          <p className="feedback" role="status">Loading devices…</p>
        )}
        {inventory?.state === 'error' && (
          <div className="feedback">
            <p role="alert">Couldn’t load devices. Check that the NetPulse API is running.</p>
            <button type="button" onClick={refresh}>Try again</button>
          </div>
        )}
        {devices?.length === 0 && (
          <p className="feedback" role="status">
            {query ? 'No devices match these filters.' : 'No devices registered yet.'}
          </p>
        )}
        {devices && devices.length > 0 && <DeviceTable devices={devices} />}
      </section>

      {showAddDevice && (
        <AddDeviceDialog onClose={() => setShowAddDevice(false)} onRegistered={(device) => {
          setSuccess(`Device ${device.device_id} added.`)
          refresh()
        }} />
      )}
    </main>
  )
}
