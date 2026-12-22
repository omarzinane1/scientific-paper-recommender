import { mockApi } from './mock'
import { restApi } from './rest'
import type { AuthApi } from './types'

const mode = import.meta.env.VITE_API_MODE ?? 'hybrid'

export const isMockMode = mode === 'mock'

const auth: AuthApi = isMockMode
  ? mockApi.auth
  : restApi.auth

export const api =
  isMockMode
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