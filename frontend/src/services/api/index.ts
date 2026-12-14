import { mockApi } from './mock'
import { restApi } from './rest'
import type { AuthApi } from './types'

const mode = import.meta.env.VITE_API_MODE ?? 'hybrid'

const auth: AuthApi = mode === 'mock' ? mockApi.auth : restApi.auth

export const api =
  mode === 'mock'
    ? mockApi
    : {
        ...mockApi,
        ...restApi,
        auth,
        reset() {
          mockApi.reset()
        },
      }

export { mockApi }
export * from './types'
