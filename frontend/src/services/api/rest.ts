import {
  apiRequest,
  clearCsrfToken,
  refreshCsrf,
  setCsrfToken,
} from './http'
import { ApiError } from './types'
import type { AuthApi, User } from './types'

interface AuthPayload {
  user: User
  csrf_token: string
}

async function completeAuth(
  path: string,
  body: Record<string, string>,
): Promise<User> {
  await refreshCsrf()
  const payload = await apiRequest<AuthPayload>(path, {
    method: 'POST',
    body,
    csrf: true,
  })
  setCsrfToken(payload.csrf_token)
  return payload.user
}

export const restAuthApi: AuthApi = {
  async me() {
    try {
      return await apiRequest<User>('/me')
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) return null
      throw error
    }
  },

  login(email, password) {
    return completeAuth('/auth/login', { email, password })
  },

  register(displayName, email, password) {
    return completeAuth('/auth/register', {
      display_name: displayName,
      email,
      password,
    })
  },

  async logout() {
    await apiRequest<void>('/auth/logout', { method: 'POST', csrf: true })
    clearCsrfToken()
  },

  async deleteAccount(password) {
    await apiRequest<void>('/me', {
      method: 'DELETE',
      body: { password },
      csrf: true,
    })
    clearCsrfToken()
  },
}
