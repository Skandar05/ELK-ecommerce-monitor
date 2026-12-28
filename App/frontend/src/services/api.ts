

export function apiUrl(path: string): string {
  return path.startsWith('/') ? path : `/${path}`
}

export async function getApiError(response: Response): Promise<string> {
  try {
    const body: unknown = await response.json()
    if (
      typeof body === 'object'
      && body !== null
      && 'error' in body
      && typeof body.error === 'string'
    ) {
      return body.error
    }
  } catch {
    // A non-JSON response still gets a useful HTTP status message below.
  }

  return `La requête a échoué (HTTP ${response.status}).`
}
