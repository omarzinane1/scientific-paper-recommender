export type RatingValue = 'like' | 'dislike'
export type AnswerValue = RatingValue | 'skip'
export type OnboardingStatus = 'active' | 'completed'
export type Role = 'user' | 'admin'
export type PaperSort = 'relevance' | 'recent' | 'title'

export interface User {
  id: string
  email: string
  display_name: string
  role: Role
  onboarding_completed: boolean
}

export interface AuthApi {
  me(): Promise<User | null>
  login(email: string, password: string): Promise<User>
  register(
    displayName: string,
    email: string,
    password: string,
  ): Promise<User>
  logout(): Promise<void>
  deleteAccount(password: string): Promise<void>
}

export interface Paper {
  id: string
  title: string
  abstract: string
  authors: string[]
  categories: string[]
  published_at: string | null
  source_url: string
  my_rating: RatingValue | null
  is_favorite: boolean
}

export interface Page<T> {
  items: T[]
  page: number
  limit: number
  total: number
}

export interface PaperQuery {
  q?: string
  category?: string
  page?: number
  limit?: number
  sort?: PaperSort
}

export interface RankedPaper {
  paper: Paper
  rank: number
  score: number
  /** Explication facultative fournie par le moteur (P1). */
  explanation?: string
  model_version: string
}

export interface OnboardingSession {
  id: string
  status: OnboardingStatus
  budget: number
  asked_count: number
  answered_count: number
  usable_count: number
  can_finish: boolean
  model_version: string
}

export interface Question {
  id: string
  position: number
  paper: Paper
}

export interface ProfileSummary {
  interests: string[]
  model_version: string
}

export interface RatingEntry {
  paper: Paper
  value: RatingValue
}

export interface ExperimentRun {
  id: string
  method: string
  budget: number
  metrics: Record<string, number>
  model_version: string
  created_at: string
}

export interface AnswerResult {
  session: OnboardingSession
  question_id: string
  value: AnswerValue
}

export interface NextQuestionResult {
  session: OnboardingSession
  question: Question | null
}

export interface RatingResult {
  paper_id: string
  value: RatingValue | null
}

export interface FavoriteResult {
  paper_id: string
  is_favorite: boolean
}

export class ApiError extends Error {
  status: number
  code: string
  fields?: Record<string, string>

  constructor(
    code: string,
    status: number,
    message: string,
    fields?: Record<string, string>,
  ) {
    super(message)
    this.name = 'ApiError'
    this.code = code
    this.status = status
    this.fields = fields
  }
}
