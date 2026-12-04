type ApiPath = '/auth/login' | '/auth/me' | '/devices' | '/analytics/devices' | `/devices?${string}` | `/devices/${string}`

export type ApiRequest = (path: ApiPath, options?: RequestInit) => Promise<Response>

export function apiRequest(path: ApiPath, options: RequestInit = {}, accessToken?: string) {
  const headers = new Headers(options.headers)
  headers.set('Accept', 'application/json')
  if (accessToken) headers.set('Authorization', `Bearer ${accessToken}`)
  return fetch(path, { ...options, headers, credentials: 'omit', redirect: 'error' })
}

export class ApiError extends Error {
  constructor(response: Response, fallback: string) {
    super(response.status === 403 ? 'Admin permission is required for this action.' : fallback)
  }
}
