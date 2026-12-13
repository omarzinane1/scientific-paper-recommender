import { mockApi } from './mock'
import { restAuthApi } from './rest'
import type { AuthApi } from './types'

const mode = import.meta.env.VITE_API_MODE ?? 'hybrid'
const auth: AuthApi = mode === 'mock' ? mockApi.auth : restAuthApi

export const api = {
  ...mockApi,
  auth,
}

export { mockApi }
export * from './types'
