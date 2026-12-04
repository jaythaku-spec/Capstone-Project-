import { useEffect, useRef, useState, type FormEvent } from 'react'
import { ApiError, type ApiClient } from './api'
import {
  DEVICE_TYPES, RegistrationError, isDeviceType, registerDevice,
  type Device, type RegistrationErrors, type RegistrationField,
} from './devices'

type Props = {
  api: ApiClient
  onClose: () => void
  onRegistered: (device: Device) => void
}

function isIpv4(address: string): boolean {
  const parts = address.split('.')
  return parts.length === 4
    && parts.every((part) => /^(0|[1-9][0-9]{0,2})$/.test(part) && Number(part) <= 255)
}

export function AddDeviceDialog({ api, onClose, onRegistered }: Props) {
  const dialog = useRef<HTMLDialogElement>(null)
  const idInput = useRef<HTMLInputElement>(null)
  const inFlight = useRef(false)
  const [submitting, setSubmitting] = useState(false)
  const [errors, setErrors] = useState<RegistrationErrors>({})
  const [message, setMessage] = useState('')

  useEffect(() => {
    if (dialog.current && !dialog.current.open) {
      dialog.current.showModal()
      idInput.current?.focus()
    }
  }, [])

  function fieldProps(field: RegistrationField) {
    return {
      id: `register-${field}`,
      name: field,
      required: true,
      'aria-invalid': Boolean(errors[field]),
      'aria-describedby': errors[field] ? `register-${field}-error` : undefined,
      onChange: () => {
        if (errors[field]) setErrors((current) => ({ ...current, [field]: undefined }))
        if (message) setMessage('')
      },
    }
  }

  function fieldError(field: RegistrationField) {
    return errors[field] && (
      <span id={`register-${field}-error`} className="field-error">{errors[field]}</span>
    )
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (inFlight.current) return

    const form = event.currentTarget
    const data = new FormData(form)
    const device_id = String(data.get('device_id') ?? '').trim()
    const name = String(data.get('name') ?? '').trim()
    const device_type = String(data.get('device_type') ?? '')
    const ip_address = String(data.get('ip_address') ?? '').trim()
    const validDeviceType = isDeviceType(device_type)
    const nextErrors: RegistrationErrors = {}
    if (!device_id) nextErrors.device_id = 'Enter a device ID.'
    if (!name) nextErrors.name = 'Enter a device name.'
    if (!validDeviceType) nextErrors.device_type = 'Choose a device type.'
    if (!isIpv4(ip_address)) {
      nextErrors.ip_address = ip_address ? 'Enter a valid IPv4 address.' : 'Enter an IP address.'
    }

    setMessage('')
    setErrors(nextErrors)
    const [firstInvalid] = Object.keys(nextErrors)
    if (!validDeviceType || firstInvalid) {
      const field = firstInvalid ? form.elements.namedItem(firstInvalid) : null
      if (field instanceof HTMLElement) field.focus()
      return
    }

    inFlight.current = true
    setSubmitting(true)
    try {
      const registered = await registerDevice(api, { device_id, name, device_type, ip_address })
      onRegistered(registered)
      dialog.current?.close()
    } catch (error) {
      if (error instanceof RegistrationError) {
        setErrors(error.fields)
        setMessage(error.message)
      } else if (error instanceof ApiError) {
        setMessage(error.message)
      } else {
        setMessage('Couldn’t confirm registration. Check the connection and try again.')
      }
    } finally {
      inFlight.current = false
      setSubmitting(false)
    }
  }

  return (
    <dialog
      ref={dialog}
      className="device-dialog"
      aria-labelledby="register-title"
      onClose={onClose}
      onCancel={(event) => { if (inFlight.current) event.preventDefault() }}
    >
      <div className="dialog-heading">
        <h2 id="register-title">Add Device</h2>
        <button
          className="icon-button" type="button" aria-label="Close Add Device"
          disabled={submitting} onClick={() => dialog.current?.close()}
        >×</button>
      </div>
      <form noValidate onSubmit={submit}>
        <fieldset className="registration-fields" disabled={submitting}>
          <div className="field">
            <label htmlFor="register-device_id">Device ID</label>
            <input {...fieldProps('device_id')} ref={idInput} placeholder="RTR-106" autoComplete="off" maxLength={64} />
            {fieldError('device_id')}
          </div>
          <div className="field">
            <label htmlFor="register-name">Device name</label>
            <input {...fieldProps('name')} placeholder="Chennai-Edge-Router" autoComplete="off" maxLength={120} />
            {fieldError('name')}
          </div>
          <div className="field">
            <label htmlFor="register-device_type">Device type</label>
            <select {...fieldProps('device_type')} defaultValue="">
              <option value="" disabled>Select a device type</option>
              {DEVICE_TYPES.map((type) => <option key={type} value={type}>{type}</option>)}
            </select>
            {fieldError('device_type')}
          </div>
          <div className="field">
            <label htmlFor="register-ip_address">IP address</label>
            <input {...fieldProps('ip_address')} placeholder="192.168.80.10" inputMode="decimal" autoComplete="off" />
            {fieldError('ip_address')}
          </div>
        </fieldset>
        {message && <p className="form-error" role="alert">{message}</p>}
        {submitting && <span className="visually-hidden" role="status">Registering device…</span>}
        <div className="dialog-actions">
          <button className="secondary-button" type="button" disabled={submitting} onClick={() => dialog.current?.close()}>
            Cancel
          </button>
          <button type="submit" disabled={submitting}>{submitting ? 'Adding…' : 'Add Device'}</button>
        </div>
      </form>
    </dialog>
  )
}
