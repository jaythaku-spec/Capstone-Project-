export type ApiClient = (path: string, options?: RequestInit) => Promise<Response>

export class ApiError extends Error {
  constructor(readonly status: number, message: string) {
    super(message)
  }
}

export async function apiRequest(path: string, options: RequestInit = {}, token?: string): Promise<Response> {
  const url = new URL(`/api${path}`, window.location.origin)
  if (!path.startsWith('/') || url.origin !== window.location.origin || !url.pathname.startsWith('/api/')) {
    throw new Error('Invalid API route')
  }

  const headers = new Headers(options.headers)
  headers.set('Accept', 'application/json')
  if (token) headers.set('Authorization', `Bearer ${token}`)

  return fetch(url, {
    ...options,
    headers,
    cache: 'no-store',
    credentials: 'omit',
    redirect: 'error',
  })
}

export async function fetchJson(api: ApiClient, path: string, signal: AbortSignal): Promise<unknown> {
  const response = await api(path, { signal })
  if (!response.ok) throw new ApiError(response.status, 'The API could not complete the request.')
  return response.json()
}
