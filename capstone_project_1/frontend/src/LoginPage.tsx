import { useRef, useState, type FormEvent } from 'react'
import { ApiError } from './api'
import { useAuth } from './auth'

export function LoginPage() {
  const { signIn, notice } = useAuth()
  const [visible, setVisible] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const inFlight = useRef(false)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (inFlight.current) return
    const form = event.currentTarget
    const data = new FormData(form)
    const username = String(data.get('username') ?? '')
    const password = String(data.get('password') ?? '')
    inFlight.current = true
    setBusy(true)
    setError('')
    try {
      await signIn(username, password)
      form.reset()
    } catch (problem) {
      setError(problem instanceof ApiError ? problem.message : 'Couldn’t sign in. Check your connection and try again.')
    } finally {
      const field = form.elements.namedItem('password')
      if (field instanceof HTMLInputElement) field.value = ''
      setVisible(false)
      setBusy(false)
      inFlight.current = false
    }
  }

  return (
    <main className="login-page">
      <section className="login-hero" aria-label="NetPulse">
        <div className="login-brand"><span className="brand-mark" aria-hidden="true">NP</span><strong>NetPulse</strong></div>
        <div className="login-hero-title">Network operations</div>
        <p>Monitor device health, inventory, and alerts.</p>
        <div className="signal-diagram" aria-hidden="true">
          <i className="signal-ring signal-ring-outer" /><i className="signal-ring signal-ring-inner" />
          <i className="signal-node signal-node-top" /><i className="signal-node signal-node-left" />
          <i className="signal-node signal-node-right" /><i className="signal-node signal-node-bottom" />
        </div>
      </section>
      <section className="login-panel" aria-labelledby="sign-in-title">
        <div className="login-card">
          <h1 id="sign-in-title">Sign in to NetPulse</h1>
          {notice && <p className="login-notice" role="status">{notice}</p>}
          <form className="login-form" onSubmit={submit}>
            <div className="field">
              <label htmlFor="login-username">Username</label>
              <input id="login-username" name="username" autoComplete="username" autoCapitalize="none"
                maxLength={64} required disabled={busy} />
            </div>
            <div className="field">
              <label htmlFor="login-password">Password</label>
              <div className="password-entry">
                <input id="login-password" name="password" type={visible ? 'text' : 'password'}
                  autoComplete="current-password" maxLength={256} required disabled={busy} />
                <button type="button" className="password-toggle" aria-controls="login-password"
                  onClick={() => setVisible((value) => !value)} disabled={busy}>{visible ? 'Hide' : 'Show'}</button>
              </div>
            </div>
            {error && <p className="form-error login-error" role="alert">{error}</p>}
            <button className="sign-in-button" type="submit" disabled={busy}>{busy ? 'Signing in…' : 'Sign in'}</button>
          </form>
        </div>
      </section>
    </main>
  )
}
