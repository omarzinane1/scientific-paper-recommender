import { ApiError } from './types'

const BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? '/api/v1').replace(
  /\/+$/,
  '',
)

let csrfToken: string | null = null

interface ErrorPayload {
  error?: {
    code?: string
    message?: string
    fields?: Record<string, string>
  }
}

interface RequestOptions {
  method?: string
  body?: unknown
  csrf?: boolean
  retry?: boolean
}

async function readJson(response: Response): Promise<unknown> {
  if (response.status === 204) return null
  const text = await response.text()
  if (!text) return null
  try {
    return JSON.parse(text)
  } catch {
    return null
  }
}

export async function refreshCsrf(): Promise<string> {
  const payload = await apiRequest<{ csrf_token: string }>('/auth/csrf')
  csrfToken = payload.csrf_token
  return csrfToken
}

export function setCsrfToken(token: string) {
  csrfToken = token
}

export function clearCsrfToken() {
  csrfToken = null
}

export function resetRestState() {
  csrfToken = null
}

export async function apiRequest<T>(
  path: string,
  options: RequestOptions = {},
): Promise<T> {
  const headers = new Headers({ Accept: 'application/json' })
  if (options.body !== undefined) {
    headers.set('Content-Type', 'application/json')
  }
  if (options.csrf) {
    headers.set('X-CSRF-Token', csrfToken ?? (await refreshCsrf()))
  }

  let response: Response
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      method: options.method ?? 'GET',
      credentials: 'include',
      headers,
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
    })
  } catch {
    throw new ApiError(
      'NETWORK_ERROR',
      0,
      'Serveur injoignable. Vérifiez la connexion.',
    )
  }

  const payload = (await readJson(response)) as T | ErrorPayload | null
  if (!response.ok) {
    const error = (payload as ErrorPayload | null)?.error
    if (
      options.csrf &&
      response.status === 403 &&
      error?.code === 'CSRF_INVALID' &&
      !options.retry
    ) {
      await refreshCsrf()
      return apiRequest<T>(path, { ...options, retry: true })
    }
    throw new ApiError(
      error?.code ?? 'HTTP_ERROR',
      response.status,
      error?.message ?? 'Une erreur est survenue.',
      error?.fields,
    )
  }

  return payload as T
}
