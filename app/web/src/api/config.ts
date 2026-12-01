/**
 * The API always lives on the same origin as the web app, because FastAPI
 * serves both: the API under /api and this app at /.
 */
export const API_BASE = '/api'

export const LOGIN_URL = `${API_BASE}/auth/login`
