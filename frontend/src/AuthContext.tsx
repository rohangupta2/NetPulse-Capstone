import { createContext, useContext, useRef, useState, type ReactNode } from 'react'
import { apiRequest, type ApiRequest } from './api'

type User = { username: string; role: 'admin' | 'viewer'; is_active: boolean }
export type AuthSession = { user: User; request: ApiRequest }

type Auth = {
  session: AuthSession | null
  signIn: (username: string, password: string, signal: AbortSignal) => Promise<boolean>
  signOut: () => void
}

const AuthContext = createContext<Auth | null>(null)

export function useAuth() {
  const auth = useContext(AuthContext)
  if (!auth) throw new Error('AuthProvider is missing')
  return auth
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<AuthSession | null>(null)
  const active = useRef<AbortController | null>(null)

  function signOut() {
    active.current?.abort()
    active.current = null
    setSession(null)
  }

  async function signIn(username: string, password: string, signal: AbortSignal) {
    const response = await apiRequest('/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password }),
      signal,
    })
    if (response.status === 401 || response.status === 422) return false
    if (!response.ok) throw new Error('Sign-in request failed')
    const result = await response.json() as { access_token?: unknown } | null
    const accessToken = result?.access_token
    if (typeof accessToken !== 'string' || !accessToken) throw new Error('Unexpected sign-in response')

    const profile = await apiRequest('/auth/me', { signal }, accessToken)
    if (!profile.ok) throw new Error('Profile request failed')
    const user = await profile.json() as Partial<User> | null
    if (!user || typeof user.username !== 'string' || !user.is_active ||
        (user.role !== 'admin' && user.role !== 'viewer')) throw new Error('Unexpected profile response')
    signal.throwIfAborted()

    active.current?.abort()
    const controller = new AbortController()
    active.current = controller
    const request: ApiRequest = async (path, options = {}) => {
      const signal = options.signal
        ? AbortSignal.any([options.signal, controller.signal])
        : controller.signal
      const response = await apiRequest(path, { ...options, signal }, accessToken)
      if (response.status === 401 && active.current === controller) signOut()
      signal.throwIfAborted()
      return response
    }
    setSession({ user: { username: user.username, role: user.role, is_active: true }, request })
    return true
  }

  return <AuthContext.Provider value={{ session, signIn, signOut }}>{children}</AuthContext.Provider>
}
