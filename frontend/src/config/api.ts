const DEFAULT_API_ORIGIN = 'https://monelu-production.up.railway.app'

export function apiOrigin(configured: string | undefined): string {
  return (configured?.trim() || DEFAULT_API_ORIGIN).replace(/\/+$/, '')
}

export const API_BASE = apiOrigin(process.env.NEXT_PUBLIC_API_URL)

export const API_DOCS_URL = `${API_BASE}/docs`

export const API_OPENAPI_URL = `${API_BASE}/openapi.json`
