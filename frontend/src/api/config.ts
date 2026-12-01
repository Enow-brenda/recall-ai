/**
 * Where the API lives. The backend serves the app and the API from one origin,
 * so this is a relative path; in development Vite proxies /api to FastAPI.
 */
export const API_BASE: string = (import.meta.env.VITE_API_BASE as string | undefined) ?? '/api'

export const LOGIN_URL = `${API_BASE}/auth/login`
