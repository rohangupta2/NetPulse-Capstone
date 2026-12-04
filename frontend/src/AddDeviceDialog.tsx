import { useEffect, useRef, useState, type FormEvent } from 'react'
import { ApiError, type ApiRequest } from './api'
import {
  DEVICE_TYPES,
  registerDevice,
  RegistrationError,
  type Device,
  type RegistrationField,
} from './devices'

type FieldErrors = Partial<Record<RegistrationField, string>>

function validIpv4(address: string) {
  const parts = address.split('.')
  return parts.length === 4 && parts.every((part) => /^(0|[1-9][0-9]{0,2})$/.test(part) && Number(part) <= 255)
}

export function AddDeviceDialog({
  request,
  onDismiss,
  onRegistered,
}: {
  request: ApiRequest
  onDismiss: () => void
  onRegistered: (device: Device) => void
}) {
  const dialog = useRef<HTMLDialogElement>(null)
  const [errors, setErrors] = useState<FieldErrors>({})
  const [message, setMessage] = useState('')
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    const element = dialog.current
    element?.showModal()
    return () => element?.close()
  }, [])

  function dismiss() {
    dialog.current?.close()
    onDismiss()
  }

  function fieldFeedback(field: RegistrationField) {
    return {
      'aria-invalid': errors[field] ? true : undefined,
      'aria-describedby': errors[field] ? `add-${field}-error` : undefined,
    }
  }

  function fieldError(field: RegistrationField) {
    return errors[field] && <span id={`add-${field}-error`} className="field-error">{errors[field]}</span>
  }

  function clearFieldError(field: RegistrationField) {
    if (!errors[field]) return
    const remaining = { ...errors, [field]: undefined }
    setErrors(remaining)
    if (!Object.values(remaining).some(Boolean)) setMessage('')
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (submitting) return
    const form = new FormData(event.currentTarget)
    const value = (key: RegistrationField) => String(form.get(key) ?? '').trim()
    const id = value('device_id')
    const name = value('name')
    const type = DEVICE_TYPES.find((option) => option === value('device_type'))
    const address = value('ip_address')
    const validation: FieldErrors = {}

    if (!id) validation.device_id = 'Enter a device ID.'
    if (!name) validation.name = 'Enter a device name.'
    if (!type) validation.device_type = 'Select a device type.'
    if (!validIpv4(address)) validation.ip_address = 'Enter a valid IPv4 address, such as 192.168.80.10.'

    setMessage('')
    setErrors(validation)
    if (Object.keys(validation).length > 0 || !type) {
      setMessage('Check the highlighted fields.')
      return
    }

    setSubmitting(true)
    try {
      const registered = await registerDevice(request, {
        device_id: id, name, device_type: type, ip_address: address,
      })
      dialog.current?.close()
      onRegistered(registered)
    } catch (error) {
      if (error instanceof RegistrationError) {
        setErrors(error.fields)
        setMessage(error.message)
      } else {
        setMessage(error instanceof ApiError ? error.message : 'Couldn’t save the device. Try again.')
      }
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <dialog
      ref={dialog}
      className="device-dialog"
      aria-labelledby="add-device-title"
      onCancel={(event) => { event.preventDefault(); if (!submitting) dismiss() }}
    >
      <h2 id="add-device-title">Add Device</h2>
      <p className="dialog-intro">Register a device in the NetPulse inventory.</p>
      <form noValidate onSubmit={submit} aria-busy={submitting}>
        <fieldset disabled={submitting} className="device-fields">
          <div className="device-field">
            <label htmlFor="add-device-id">Device ID</label>
            <input
              id="add-device-id" name="device_id" required maxLength={64} placeholder="RTR-106"
              onChange={() => clearFieldError('device_id')} {...fieldFeedback('device_id')}
            />
            {fieldError('device_id')}
          </div>
          <div className="device-field">
            <label htmlFor="add-name">Device name</label>
            <input
              id="add-name" name="name" required maxLength={120} placeholder="Chennai-Edge-Router"
              onChange={() => clearFieldError('name')} {...fieldFeedback('name')}
            />
            {fieldError('name')}
          </div>
          <div className="device-field">
            <label htmlFor="add-type">Device type</label>
            <select
              id="add-type" name="device_type" defaultValue="" required
              onChange={() => clearFieldError('device_type')} {...fieldFeedback('device_type')}
            >
              <option value="" disabled>Select a device type</option>
              <option value="router">Router</option>
              <option value="switch">Switch</option>
              <option value="server">Server</option>
            </select>
            {fieldError('device_type')}
          </div>
          <div className="device-field">
            <label htmlFor="add-ipv4">IPv4 address</label>
            <input
              id="add-ipv4" name="ip_address" required inputMode="decimal" placeholder="192.168.80.10"
              onChange={() => clearFieldError('ip_address')} {...fieldFeedback('ip_address')}
            />
            {fieldError('ip_address')}
          </div>
        </fieldset>
        {message && <p className="form-error" role="alert">{message}</p>}
        <div className="dialog-actions">
          <button className="secondary-button" type="button" onClick={dismiss} disabled={submitting}>Cancel</button>
          <button className="primary-button" type="submit" disabled={submitting}>{submitting ? 'Saving…' : 'Add Device'}</button>
        </div>
      </form>
    </dialog>
  )
}
