import { createContext, useCallback, useContext, useRef, useState, type ReactNode } from 'react'
import { ApiError, apiRequest, type ApiClient } from './api'

export type UserRole = 'admin' | 'viewer'

export type UserProfile = {
  username: string
  role: UserRole
  is_active: boolean
  created_at: string
}

type Session = { token: string; requests: AbortController }
type Auth = {
  user: UserProfile | null
  notice: string
  signIn: (username: string, password: string) => Promise<void>
  signOut: () => void
  api: ApiClient
}

const AuthContext = createContext<Auth | null>(null)

function isUserProfile(data: unknown): data is UserProfile {
  if (typeof data !== 'object' || data === null) return false
  const user = data as Record<string, unknown>
  return typeof user.username === 'string' && (user.role === 'admin' || user.role === 'viewer')
    && user.is_active === true && typeof user.created_at === 'string'
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const current = useRef<Session>(null)
  const [user, setUser] = useState<UserProfile | null>(null)
  const [notice, setNotice] = useState('')

  const clearSession = useCallback((message = '') => {
    current.current?.requests.abort()
    current.current = null
    setUser(null)
    setNotice(message)
  }, [])

  const signIn = useCallback(async (username: string, password: string) => {
    setNotice('')
    const signal = AbortSignal.timeout(15000)
    const response = await apiRequest('/auth/login', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password }), signal,
    })
    if (response.status === 401) throw new ApiError(401, 'Incorrect username or password.')
    if (response.status === 422) throw new ApiError(422, 'Enter a valid username and password.')
    if (!response.ok) throw new Error('Login failed')

    const login = await response.json() as { access_token?: unknown; token_type?: unknown }
    if (typeof login.access_token !== 'string' || login.token_type !== 'bearer') throw new Error('Invalid login response')
    const profileResponse = await apiRequest('/auth/me', { signal }, login.access_token)
    if (!profileResponse.ok) throw new Error('Profile request failed')
    const profile: unknown = await profileResponse.json()
    if (!isUserProfile(profile)) throw new Error('Invalid profile response')

    current.current = { token: login.access_token, requests: new AbortController() }
    setUser(profile)
  }, [])

  const api: ApiClient = useCallback(async (path, options = {}) => {
    const session = current.current
    if (!session) throw new ApiError(401, 'Sign in to continue.')
    const signal = options.signal
      ? AbortSignal.any([session.requests.signal, options.signal])
      : session.requests.signal
    const response = await apiRequest(path, { ...options, signal }, session.token)
    if (current.current !== session || signal.aborted) throw new DOMException('Request cancelled', 'AbortError')
    if (response.status === 401) {
      clearSession('Your session ended. Sign in again to continue.')
      throw new ApiError(401, 'Sign in to continue.')
    }
    if (response.status === 403) throw new ApiError(403, 'Your role does not allow this action.')
    return response
  }, [clearSession])

  return (
    <AuthContext.Provider value={{ user, notice, signIn, signOut: () => clearSession(), api }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth(): Auth {
  const auth = useContext(AuthContext)
  if (!auth) throw new Error('AuthProvider is required')
  return auth
}
