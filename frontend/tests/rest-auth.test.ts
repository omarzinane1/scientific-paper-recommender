import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import {
  resetRestState,
  setCsrfToken,
} from '@/services/api/http'
import { restAuthApi } from '@/services/api/rest'
import type { User } from '@/services/api/types'

const demoUser: User = {
  id: 'user-demo',
  email: 'demo@research.dev',
  display_name: 'Demo User',
  role: 'user',
  onboarding_completed: false,
}

function json(body: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    text: async () => JSON.stringify(body),
  } as Response
}

function empty(status = 204): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    text: async () => '',
  } as Response
}

function requestInit(call: unknown[]): RequestInit {
  return call[1] as RequestInit
}

function headersOf(call: unknown[]): Headers {
  return requestInit(call).headers as Headers
}

describe('REST auth client', () => {
  const fetchMock = vi.fn()

  beforeEach(() => {
    resetRestState()
    fetchMock.mockReset()
    vi.stubGlobal('fetch', fetchMock)
  })

  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('fetches CSRF before login and uses the rotated token', async () => {
    fetchMock
      .mockResolvedValueOnce(json({ csrf_token: 'csrf-1' }))
      .mockResolvedValueOnce(
        json({ user: demoUser, csrf_token: 'csrf-2' }),
      )

    const user = await restAuthApi.login(
      'demo@research.dev',
      'demo-password-123',
    )

    expect(user).toEqual(demoUser)
    expect(fetchMock).toHaveBeenCalledTimes(2)
    expect(fetchMock.mock.calls[0]?.[0]).toBe('/api/v1/auth/csrf')

    const loginCall = fetchMock.mock.calls[1] ?? []
    expect(loginCall[0]).toBe('/api/v1/auth/login')
    expect(requestInit(loginCall)).toMatchObject({
      method: 'POST',
      credentials: 'include',
    })
    expect(headersOf(loginCall).get('X-CSRF-Token')).toBe('csrf-1')
    expect(JSON.parse(String(requestInit(loginCall).body))).toEqual({
      email: 'demo@research.dev',
      password: 'demo-password-123',
    })
  })

  it('returns null when the session is absent', async () => {
    fetchMock.mockResolvedValueOnce(
      json(
        {
          error: {
            code: 'UNAUTHENTICATED',
            message: 'Session absente ou expirée.',
          },
        },
        401,
      ),
    )

    await expect(restAuthApi.me()).resolves.toBeNull()
  })

  it('sends the password and CSRF token when deleting the account', async () => {
    setCsrfToken('csrf-session')
    fetchMock.mockResolvedValueOnce(empty())

    await restAuthApi.deleteAccount('demo-password-123')

    const call = fetchMock.mock.calls[0] ?? []
    expect(call[0]).toBe('/api/v1/me')
    expect(requestInit(call)).toMatchObject({
      method: 'DELETE',
      credentials: 'include',
    })
    expect(headersOf(call).get('X-CSRF-Token')).toBe('csrf-session')
    expect(JSON.parse(String(requestInit(call).body))).toEqual({
      password: 'demo-password-123',
    })
  })

  it('maps backend errors to ApiError', async () => {
    setCsrfToken('csrf-session')
    fetchMock.mockResolvedValueOnce(
      json(
        {
          error: {
            code: 'INVALID_PASSWORD',
            message: 'Mot de passe incorrect.',
            fields: { password: 'Mot de passe incorrect.' },
          },
        },
        403,
      ),
    )

    await expect(restAuthApi.deleteAccount('bad')).rejects.toMatchObject({
      code: 'INVALID_PASSWORD',
      status: 403,
      message: 'Mot de passe incorrect.',
      fields: { password: 'Mot de passe incorrect.' },
    })
  })

  it('refreshes CSRF once and retries a rejected mutation', async () => {
    setCsrfToken('stale-token')
    fetchMock
      .mockResolvedValueOnce(
        json(
          { error: { code: 'CSRF_INVALID', message: 'Jeton invalide.' } },
          403,
        ),
      )
      .mockResolvedValueOnce(json({ csrf_token: 'fresh-token' }))
      .mockResolvedValueOnce(empty())

    await expect(restAuthApi.logout()).resolves.toBeUndefined()

    expect(fetchMock).toHaveBeenCalledTimes(3)
    expect(fetchMock.mock.calls[1]?.[0]).toBe('/api/v1/auth/csrf')
    const retry = fetchMock.mock.calls[2] ?? []
    expect(retry[0]).toBe('/api/v1/auth/logout')
    expect(headersOf(retry).get('X-CSRF-Token')).toBe('fresh-token')
  })
})
