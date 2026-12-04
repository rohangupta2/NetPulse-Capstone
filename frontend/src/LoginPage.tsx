import { useEffect, useRef, useState, type FormEvent } from 'react'
import { useAuth } from './AuthContext'
import './login.css'

export function LoginPage() {
  const { signIn } = useAuth()
  const pending = useRef<AbortController | null>(null)
  const [showPassword, setShowPassword] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => () => pending.current?.abort(), [])

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (pending.current) return
    const form = event.currentTarget
    const fields = new FormData(form)
    const password = form.elements.namedItem('password') as HTMLInputElement
    const controller = new AbortController()
    pending.current = controller
    setSubmitting(true)
    setError('')

    try {
      const signedIn = await signIn(String(fields.get('username')).trim(), String(fields.get('password')), controller.signal)
      if (!signedIn && !controller.signal.aborted) setError('Username or password is incorrect.')
    } catch {
      if (!controller.signal.aborted) setError('Couldn’t sign in. Check that the API is running and try again.')
    } finally {
      pending.current = null
      if (!controller.signal.aborted) {
        password.value = ''
        setShowPassword(false)
        setSubmitting(false)
      }
    }
  }

  return (
    <main className="login-page">
      <section className="login-card" aria-labelledby="login-title">
        <h1 id="login-title">Sign in</h1>
        <p className="subtitle">Use your NetPulse account to open the dashboard.</p>
        <form onSubmit={submit} aria-busy={submitting}>
          <fieldset className="device-fields" disabled={submitting}>
            <div className="device-field">
              <label htmlFor="login-username">Username</label>
              <input id="login-username" name="username" autoComplete="username" maxLength={64} required />
            </div>
            <div className="device-field">
              <label htmlFor="login-password">Password</label>
              <div className="password-input">
                <input id="login-password" name="password" autoComplete="current-password"
                  type={showPassword ? 'text' : 'password'} maxLength={256} required />
                <button className="secondary-button" type="button" onClick={() => setShowPassword((value) => !value)}>
                  {showPassword ? 'Hide' : 'Show'}<span className="visually-hidden"> password</span>
                </button>
              </div>
            </div>
          </fieldset>
          {error && <p className="form-error" role="alert">{error}</p>}
          <button className="primary-button sign-in" type="submit" disabled={submitting}>
            {submitting ? 'Signing in…' : 'Sign in'}
          </button>
        </form>
      </section>
    </main>
  )
}
