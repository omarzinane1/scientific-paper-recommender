import {
  apiRequest,
  clearCsrfToken,
  refreshCsrf,
  setCsrfToken,
} from './http'
import { ApiError } from './types'
import type {
  AnswerResult,
  AnswerValue,
  AuthApi,
  ExperimentRun,
  FavoriteResult,
  NextQuestionResult,
  OnboardingSession,
  Page,
  Paper,
  PaperQuery,
  ProfileSummary,
  RankedPaper,
  RatingEntry,
  RatingResult,
  RatingValue,
  User,
} from './types'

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

function query(params: Record<string, string | number | undefined>) {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined || value === '') continue
    search.set(key, String(value))
  }
  const value = search.toString()
  return value ? `?${value}` : ''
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

export const restApi = {
  auth: restAuthApi,
  papers: {
    list(queryParams: PaperQuery = {}): Promise<Page<Paper>> {
      return apiRequest<Page<Paper>>(`/papers${query({
        q: queryParams.q,
        category: queryParams.category,
        page: queryParams.page,
        limit: queryParams.limit,
        sort: queryParams.sort,
      })}`)
    },
    categories(): Promise<string[]> {
      return apiRequest<string[]>('/papers/categories')
    },
    get(id: string): Promise<Paper> {
      return apiRequest<Paper>(`/papers/${encodeURIComponent(id)}`)
    },
    rate(id: string, value: RatingValue | null): Promise<RatingResult> {
      if (value === null) {
        return apiRequest<RatingResult>(`/papers/${encodeURIComponent(id)}/rating`, {
          method: 'DELETE',
          csrf: true,
        })
      }
      return apiRequest<RatingResult>(`/papers/${encodeURIComponent(id)}/rating`, {
        method: 'PUT',
        body: { value },
        csrf: true,
      })
    },
  },
  favorites: {
    list(): Promise<Page<Paper>> {
      return apiRequest<Page<Paper>>('/favorites')
    },
    add(id: string): Promise<FavoriteResult> {
      return apiRequest<FavoriteResult>(`/favorites/${encodeURIComponent(id)}`, {
        method: 'PUT',
        csrf: true,
      })
    },
    remove(id: string): Promise<FavoriteResult> {
      return apiRequest<FavoriteResult>(`/favorites/${encodeURIComponent(id)}`, {
        method: 'DELETE',
        csrf: true,
      })
    },
  },
  recommendations: {
    list(): Promise<Page<RankedPaper>> {
      return apiRequest<Page<RankedPaper>>('/recommendations')
    },
  },
  profile: {
    get(): Promise<ProfileSummary> {
      return apiRequest<ProfileSummary>('/me/profile')
    },
    history(): Promise<Page<RatingEntry>> {
      return apiRequest<Page<RatingEntry>>('/me/profile/history')
    },
  },
  onboarding: {
    current(): Promise<OnboardingSession | null> {
      return apiRequest<OnboardingSession | null>('/onboarding/sessions/active')
    },
    start(budget: number): Promise<OnboardingSession> {
      return apiRequest<OnboardingSession>('/onboarding/sessions', {
        method: 'POST',
        body: { budget },
        csrf: true,
      })
    },
    next(sessionId: string): Promise<NextQuestionResult> {
      return apiRequest<NextQuestionResult>(
        `/onboarding/sessions/${sessionId}/next`,
        { method: 'POST', csrf: true },
      )
    },
    answer(
      sessionId: string,
      questionId: string,
      value: AnswerValue,
    ): Promise<AnswerResult> {
      return apiRequest<AnswerResult>(
        `/onboarding/sessions/${sessionId}/answers/${questionId}`,
        { method: 'PUT', body: { value }, csrf: true },
      )
    },
    complete(sessionId: string): Promise<OnboardingSession> {
      return apiRequest<OnboardingSession>(
        `/onboarding/sessions/${sessionId}/complete`,
        { method: 'POST', csrf: true },
      )
    },
  },
  admin: {
    experiments(): Promise<Page<ExperimentRun>> {
      return apiRequest<Page<ExperimentRun>>('/admin/experiments')
    },
  },
}
