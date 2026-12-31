
import Cookies from 'js-cookie';
const AUTH_TOKEN_KEY = 'logpulse_auth_token'
const AUTH_ROLE_KEY = 'logpulse_auth_role'
const AUTH_EMAIL_KEY = 'logpulse_auth_email'

export function getAuthToken(): string | null {
  return Cookies.get(AUTH_TOKEN_KEY) || null
}

export function getAuthRole(): string | null {
  return Cookies.get(AUTH_ROLE_KEY) || null
}

export function getAuthEmail(): string | null {
  return Cookies.get(AUTH_EMAIL_KEY) || null
}

export function storeAuth(token: string, role: string, email: string): void {
  Cookies.set(AUTH_TOKEN_KEY, token, { sameSite: 'strict' })
  Cookies.set(AUTH_ROLE_KEY, role, { sameSite: 'strict' })
  Cookies.set(AUTH_EMAIL_KEY, email, { sameSite: 'strict' })
}

export function clearAuth(): void {
  Cookies.remove(AUTH_TOKEN_KEY)
  Cookies.remove(AUTH_ROLE_KEY)
  Cookies.remove(AUTH_EMAIL_KEY)
}

export function apiUrl(path: string): string {
  const normalizedPath = path.startsWith('/') ? path : `/${path}`
  const baseUrl = (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, '')
  return baseUrl ? `${baseUrl}${normalizedPath}` : normalizedPath
}

export function authFetch(
  input: RequestInfo | URL,
  init: RequestInit = {},
): Promise<Response> {
  const token = getAuthToken()
  const headers = new Headers(init.headers)
  if (token) {
    headers.set('Authentication-Token', token)
  }
  return fetch(input, { ...init, headers })
}

export async function getApiError(response: Response): Promise<string> {
  try {
    const body: unknown = await response.json()
    if (typeof body === 'object' && body !== null) {
      if ('error' in body && typeof body.error === 'string') {
        return body.error
      }
      if ('message' in body && typeof body.message === 'string') {
        return body.message
      }
      if (
        'response' in body &&
        typeof body.response === 'object' &&
        body.response !== null &&
        'errors' in body.response &&
        Array.isArray(body.response.errors)
      ) {
        const errors = body.response.errors
          .filter((error): error is string => typeof error === 'string')
        if (errors.length > 0) {
          return errors.join(', ')
        }
      }
    }
  } catch {
    // A non-JSON response still gets a useful HTTP status message below.
  }

  return `La requête a échoué (HTTP ${response.status}).`
}
