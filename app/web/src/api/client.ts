import type { Api } from './types'
import { mockApi } from './mock'
import { realApi } from './real'

/**
 * SET `VITE_USE_MOCK_API` in app/web/.env.local:
 *   true  → in-memory sample data, no database or Google account needed
 *   unset → real calls to the Recall API under /api (the default, used for deploys)
 */
export const USE_MOCK_API: boolean = (import.meta.env.VITE_USE_MOCK_API as string | undefined) === 'true'

export const api: Api = USE_MOCK_API ? mockApi : realApi

export { ApiError } from './real'
export type { Api } from './types'
