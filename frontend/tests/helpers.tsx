import { render } from '@testing-library/react'
import type { ReactElement } from 'react'
import { MemoryRouter } from 'react-router-dom'
import { vi } from 'vitest'
import {
  AuthContext,
  type AuthContextValue,
} from '@/features/auth/auth-context'
import type { RatingValue, User } from '@/services/api/types'

export const demoUser: User = {
  id: 'user-demo',
  email: 'demo@research.dev',
  display_name: 'Demo User',
  role: 'user',
  onboarding_completed: true,
}

export function makeUser(overrides: Partial<User> = {}): User {
  return { ...demoUser, ...overrides }
}

export function makeAuth(
  overrides: Partial<AuthContextValue> = {},
): AuthContextValue {
  return {
    user: demoUser,
    loading: false,
    login: vi.fn(async () => demoUser),
    register: vi.fn(async () => demoUser),
    logout: vi.fn(async () => {}),
    deleteAccount: vi.fn(async () => {}),
    refresh: vi.fn(async () => {}),
    ...overrides,
  }
}

export function renderWithAuth(
  ui: ReactElement,
  {
    route = '/',
    auth = makeAuth(),
  }: { route?: string; auth?: AuthContextValue } = {},
) {
  const view = render(
    <MemoryRouter initialEntries={[route]}>
      <AuthContext.Provider value={auth}>{ui}</AuthContext.Provider>
    </MemoryRouter>,
  )
  return { ...view, auth }
}

export function seedUser(user: User = demoUser) {
  window.localStorage.setItem('spr.mock.user', JSON.stringify(user))
}

export function seedRatings(
  email: string,
  ratings: Record<string, RatingValue>,
) {
  window.localStorage.setItem(
    `spr.mock.ratings:${email}`,
    JSON.stringify(ratings),
  )
}

export function seedFavorites(email: string, ids: string[]) {
  window.localStorage.setItem(
    `spr.mock.favorites:${email}`,
    JSON.stringify(ids),
  )
}
