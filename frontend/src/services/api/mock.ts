import { MOCK_PAPERS, type MockPaper } from '@/mocks/papers'
import { ApiError } from './types'
import type {
  AnswerResult,
  AnswerValue,
  ExperimentRun,
  FavoriteResult,
  NextQuestionResult,
  OnboardingSession,
  Page,
  Paper,
  PaperQuery,
  ProfileSummary,
  Question,
  RankedPaper,
  RatingEntry,
  RatingResult,
  RatingValue,
  Role,
  User,
} from './types'

const STORAGE = {
  user: 'spr.mock.user',
  ratings: 'spr.mock.ratings',
  onboarding: 'spr.mock.onboarding',
  favorites: 'spr.mock.favorites',
} as const

const MODEL_VERSION = 'mock-v1'
const MAX_RESULTS = 10
const ALLOWED_BUDGETS = [0, 3, 5, 10, 20] as const

const POPULARITY_MIN = Math.min(...MOCK_PAPERS.map((paper) => paper.popularity))
const POPULARITY_MAX = Math.max(...MOCK_PAPERS.map((paper) => paper.popularity))

type Ratings = Record<string, RatingValue>

interface StoredQuestion {
  id: string
  position: number
  paper_id: string
  status: 'pending' | 'answered' | 'cancelled'
  value?: AnswerValue
}

interface StoredOnboarding {
  id: string
  status: 'active' | 'completed'
  budget: number
  asked_count: number
  answered_count: number
  usable_count: number
  model_version: string
  created_at: string
  completed_at: string | null
  asked_paper_ids: string[]
  questions: StoredQuestion[]
  pending_question_id: string | null
}

function hasStorage() {
  return (
    typeof window !== 'undefined' &&
    typeof window.localStorage !== 'undefined'
  )
}

function read<T>(key: string, fallback: T): T {
  if (!hasStorage()) return fallback
  try {
    const raw = window.localStorage.getItem(key)
    return raw ? (JSON.parse(raw) as T) : fallback
  } catch {
    return fallback
  }
}

function write(key: string, value: unknown) {
  if (!hasStorage()) return
  window.localStorage.setItem(key, JSON.stringify(value))
}

function remove(key: string) {
  if (!hasStorage()) return
  window.localStorage.removeItem(key)
}

function delay(ms = 220) {
  return new Promise<void>((resolve) => setTimeout(resolve, ms))
}

let queue: Promise<unknown> = Promise.resolve()

function serialized<T>(task: () => Promise<T>): Promise<T> {
  const run = queue.then(task, task)
  queue = run.then(
    () => undefined,
    () => undefined,
  )
  return run
}

function uid(prefix: string) {
  if (typeof crypto !== 'undefined' && 'randomUUID' in crypto) {
    return `${prefix}-${crypto.randomUUID()}`
  }
  return `${prefix}-${Date.now()}-${Math.random().toString(16).slice(2)}`
}

function readUser() {
  return read<User | null>(STORAGE.user, null)
}

function writeUser(user: User) {
  write(STORAGE.user, user)
}

function requireUser() {
  const user = readUser()
  if (!user) {
    throw new ApiError('UNAUTHENTICATED', 401, 'Session absente ou expirée.')
  }
  return user
}

function userKey(base: string) {
  const user = readUser()
  return user ? `${base}:${user.email}` : null
}

function readRatings(): Ratings {
  const key = userKey(STORAGE.ratings)
  return key ? read<Ratings>(key, {}) : {}
}

function writeRatings(ratings: Ratings) {
  const key = userKey(STORAGE.ratings)
  if (key) write(key, ratings)
}

function readOnboarding() {
  const key = userKey(STORAGE.onboarding)
  return key ? read<StoredOnboarding | null>(key, null) : null
}

function writeOnboarding(session: StoredOnboarding) {
  const key = userKey(STORAGE.onboarding)
  if (key) write(key, session)
}

function readFavorites(): string[] {
  const key = userKey(STORAGE.favorites)
  return key ? read<string[]>(key, []) : []
}

function writeFavorites(favorites: string[]) {
  const key = userKey(STORAGE.favorites)
  if (key) write(key, favorites)
}

function markOnboardingCompleted() {
  const user = readUser()
  if (!user || user.onboarding_completed) return
  writeUser({ ...user, onboarding_completed: true })
}

function toSession(session: StoredOnboarding): OnboardingSession {
  return {
    id: session.id,
    status: session.status,
    budget: session.budget,
    asked_count: session.asked_count,
    answered_count: session.answered_count,
    usable_count: session.usable_count,
    can_finish: session.status === 'active',
    model_version: session.model_version,
  }
}

function toPaper(
  paper: MockPaper,
  ratings = readRatings(),
  favorites = readFavorites(),
): Paper {
  return {
    id: paper.id,
    title: paper.title,
    abstract: paper.abstract,
    authors: paper.authors,
    categories: paper.categories,
    published_at: paper.published_at,
    source_url: paper.source_url,
    my_rating: ratings[paper.id] ?? null,
    is_favorite: favorites.includes(paper.id),
  }
}

function toQuestion(question: StoredQuestion, paper: MockPaper): Question {
  return {
    id: question.id,
    position: question.position,
    paper: toPaper(paper),
  }
}

function emailName(email: string) {
  const local = email.split('@')[0] ?? 'Chercheur'
  return local
    .replace(/[._-]+/g, ' ')
    .replace(/\b\w/g, (letter) => letter.toUpperCase())
}

function roleForEmail(email: string): Role {
  // Démo uniquement : le rôle réel est attribué côté serveur.
  return email.toLowerCase().startsWith('admin@') ? 'admin' : 'user'
}

function hashString(value: string) {
  let hash = 2166136261
  for (let index = 0; index < value.length; index += 1) {
    hash ^= value.charCodeAt(index)
    hash = Math.imul(hash, 16777619)
  }
  return (hash >>> 0) / 4294967295
}

function popularityNorm(paper: MockPaper) {
  const span = POPULARITY_MAX - POPULARITY_MIN || 1
  return (paper.popularity - POPULARITY_MIN) / span
}

function affinityMap(ratings: Ratings) {
  const scores = new Map<string, number>()
  for (const [paperId, value] of Object.entries(ratings)) {
    const paper = MOCK_PAPERS.find((candidate) => candidate.id === paperId)
    if (!paper) continue
    const delta = value === 'like' ? 1 : -1
    for (const category of paper.categories) {
      scores.set(category, (scores.get(category) ?? 0) + delta)
    }
  }
  return scores
}

function baseScore(
  paper: MockPaper,
  affinity: Map<string, number>,
  seed: string,
) {
  const affinityScore = paper.categories.reduce(
    (total, category) => total + (affinity.get(category) ?? 0),
    0,
  )
  const semanticAffinity = Math.tanh(affinityScore / 2)
  const jitter = hashString(`${paper.id}:${seed}`) * 0.18
  return 0.62 * popularityNorm(paper) + 0.28 * semanticAffinity + 0.1 + jitter
}

function topCategories(ratings: Ratings) {
  const counts = new Map<string, number>()
  for (const [paperId, value] of Object.entries(ratings)) {
    if (value !== 'like') continue
    const paper = MOCK_PAPERS.find((candidate) => candidate.id === paperId)
    if (!paper) continue
    for (const category of paper.categories) {
      counts.set(category, (counts.get(category) ?? 0) + 1)
    }
  }
  return [...counts.entries()]
    .sort((left, right) => right[1] - left[1])
    .slice(0, 4)
    .map(([category]) => category)
}

function explainRecommendation(
  paper: MockPaper,
  affinity: Map<string, number>,
  ratings: Ratings,
) {
  if (Object.keys(ratings).length === 0) {
    return 'Sélection de démonstration fondée sur la popularité du catalogue, avant tout retour.'
  }
  const liked = paper.categories.filter(
    (category) => (affinity.get(category) ?? 0) > 0,
  )
  if (liked.length > 0) {
    return `Proche des catégories que vous avez jugées pertinentes : ${liked.join(', ')}.`
  }
  const disliked = paper.categories.filter(
    (category) => (affinity.get(category) ?? 0) < 0,
  )
  if (disliked.length === paper.categories.length) {
    return 'Proposé pour diversifier vos catégories habituelles, sans préférence enregistrée pour celle-ci.'
  }
  return 'Retenu pour équilibrer les catégories de votre sélection de démonstration.'
}

function selectNextPaper(session: StoredOnboarding) {
  const ratings = readRatings()
  const asked = new Set(session.asked_paper_ids)
  const rated = new Set(Object.keys(ratings))
  const candidates = MOCK_PAPERS.filter(
    (paper) => !asked.has(paper.id) && !rated.has(paper.id),
  )
  if (candidates.length === 0) return null

  const affinity = affinityMap(ratings)
  const askedCategories = new Map<string, number>()
  for (const paperId of session.asked_paper_ids) {
    const paper = MOCK_PAPERS.find((candidate) => candidate.id === paperId)
    if (!paper) continue
    for (const category of paper.categories) {
      askedCategories.set(category, (askedCategories.get(category) ?? 0) + 1)
    }
  }

  let best = candidates[0]
  let bestScore = Number.NEGATIVE_INFINITY
  for (const paper of candidates) {
    // Mock du score hybride : popularité + affinité + pénalité de redondance.
    const redundancy = paper.categories.reduce(
      (total, category) => total + (askedCategories.get(category) ?? 0),
      0,
    )
    const score =
      baseScore(paper, affinity, `${session.id}:${session.asked_count}`) -
      redundancy * 0.14
    if (score > bestScore) {
      bestScore = score
      best = paper
    }
  }
  return best
}

async function me(): Promise<User | null> {
  await delay(60)
  return readUser()
}

async function login(email: string, password: string): Promise<User> {
  await delay()
  const normalized = email.trim().toLowerCase()
  if (!normalized || !password) {
    throw new ApiError(
      'VALIDATION_ERROR',
      422,
      'Renseignez un email et un mot de passe.',
      {
        ...(normalized ? {} : { email: 'Email requis.' }),
        ...(password ? {} : { password: 'Mot de passe requis.' }),
      },
    )
  }

  const existing = readUser()

  const role = roleForEmail(normalized)
  const user: User =
    existing && existing.email === normalized
      ? { ...existing, role }
      : {
          id: uid('user'),
          email: normalized,
          display_name: emailName(normalized),
          role,
          onboarding_completed: false,
        }

  writeUser(user)
  return user
}

async function register(
  displayName: string,
  email: string,
  password: string,
): Promise<User> {
  await delay()
  const normalized = email.trim().toLowerCase()
  const fields: Record<string, string> = {}

  if (displayName.trim().length < 2) {
    fields.display_name = 'Indiquez au moins 2 caractères.'
  }
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(normalized)) {
    fields.email = 'Format d’email invalide.'
  }
  if (password.length < 12) {
    fields.password = 'Le mot de passe doit contenir au moins 12 caractères.'
  }
  if (Object.keys(fields).length > 0) {
    throw new ApiError(
      'VALIDATION_ERROR',
      422,
      'Vérifiez les champs du formulaire.',
      fields,
    )
  }

  const user: User = {
    id: uid('user'),
    email: normalized,
    display_name: displayName.trim(),
    role: roleForEmail(normalized),
    onboarding_completed: false,
  }
  writeUser(user)
  return user
}

async function logout() {
  await delay(120)
  remove(STORAGE.user)
}

async function deleteAccount() {
  const user = requireUser()
  await delay(200)
  clearUserData(user)
  remove(STORAGE.user)
}

async function currentOnboarding(): Promise<OnboardingSession | null> {
  requireUser()
  await delay(80)
  const stored = readOnboarding()
  return stored ? toSession(stored) : null
}

function startOnboarding(budget: number) {
  return serialized(async () => {
    requireUser()
    await delay()
    const existing = readOnboarding()
    if (existing && existing.status === 'active') {
      return toSession(existing)
    }

    if (!ALLOWED_BUDGETS.includes(budget as (typeof ALLOWED_BUDGETS)[number])) {
      throw new ApiError('VALIDATION_ERROR', 422, 'Budget invalide.')
    }

    const safeBudget = budget
    const now = new Date().toISOString()
    const session: StoredOnboarding = {
      id: uid('sess'),
      status: safeBudget === 0 ? 'completed' : 'active',
      budget: safeBudget,
      asked_count: 0,
      answered_count: 0,
      usable_count: 0,
      model_version: MODEL_VERSION,
      created_at: now,
      completed_at: safeBudget === 0 ? now : null,
      asked_paper_ids: [],
      questions: [],
      pending_question_id: null,
    }

    writeOnboarding(session)
    if (session.status === 'completed') markOnboardingCompleted()
    return toSession(session)
  })
}

function nextQuestion(sessionId: string): Promise<NextQuestionResult> {
  return serialized(async () => {
    requireUser()
    await delay(180)
    const session = readOnboarding()
    if (!session || session.id !== sessionId) {
      throw new ApiError('NOT_FOUND', 404, 'Session introuvable.')
    }
    if (session.status !== 'active') {
      return { session: toSession(session), question: null }
    }

    if (session.pending_question_id) {
      const pending = session.questions.find(
        (question) => question.id === session.pending_question_id,
      )
      const paper = pending
        ? MOCK_PAPERS.find((candidate) => candidate.id === pending.paper_id)
        : undefined
      if (pending && paper) {
        return { session: toSession(session), question: toQuestion(pending, paper) }
      }
    }

    if (session.asked_count >= session.budget) {
      return { session: toSession(session), question: null }
    }

    const paper = selectNextPaper(session)
    if (!paper) {
      return { session: toSession(session), question: null }
    }

    const question: StoredQuestion = {
      id: uid('q'),
      position: session.asked_count + 1,
      paper_id: paper.id,
      status: 'pending',
    }
    session.questions.push(question)
    session.asked_paper_ids.push(paper.id)
    session.asked_count += 1
    session.pending_question_id = question.id
    writeOnboarding(session)

    return { session: toSession(session), question: toQuestion(question, paper) }
  })
}

function answerQuestion(
  sessionId: string,
  questionId: string,
  value: AnswerValue,
): Promise<AnswerResult> {
  return serialized(async () => {
    requireUser()
    await delay(160)
    const session = readOnboarding()
    if (!session || session.id !== sessionId) {
      throw new ApiError('NOT_FOUND', 404, 'Session introuvable.')
    }
    if (session.status !== 'active') {
      throw new ApiError('CONFLICT', 409, 'La session est terminée.')
    }

    const question = session.questions.find((item) => item.id === questionId)
    if (!question) {
      throw new ApiError('NOT_FOUND', 404, 'Question introuvable.')
    }
    if (question.status === 'answered') {
      if (question.value === value) {
        return {
          session: toSession(session),
          question_id: questionId,
          value,
        }
      }
      throw new ApiError(
        'CONFLICT',
        409,
        'Une réponse différente existe déjà pour cette question.',
      )
    }
    if (
      question.status !== 'pending' ||
      session.pending_question_id !== question.id
    ) {
      throw new ApiError('CONFLICT', 409, 'Cette question n’est plus en attente.')
    }

    question.status = 'answered'
    question.value = value
    session.pending_question_id = null
    session.answered_count += 1

    if (value !== 'skip') {
      session.usable_count += 1
      const ratings = readRatings()
      ratings[question.paper_id] = value
      writeRatings(ratings)
    }

    writeOnboarding(session)
    return { session: toSession(session), question_id: questionId, value }
  })
}

function completeOnboarding(sessionId: string) {
  return serialized(async () => {
    requireUser()
    await delay(160)
    const session = readOnboarding()
    if (!session || session.id !== sessionId) {
      throw new ApiError('NOT_FOUND', 404, 'Session introuvable.')
    }
    if (session.status === 'completed') {
      return toSession(session)
    }

    if (session.pending_question_id) {
      const pending = session.questions.find(
        (question) => question.id === session.pending_question_id,
      )
      if (pending) pending.status = 'cancelled'
      session.pending_question_id = null
    }
    session.status = 'completed'
    session.completed_at = new Date().toISOString()
    writeOnboarding(session)
    markOnboardingCompleted()
    return toSession(session)
  })
}

async function listRecommendations(): Promise<Page<RankedPaper>> {
  const user = requireUser()
  await delay(240)
  const ratings = readRatings()
  const session = readOnboarding()
  const asked = new Set(session?.asked_paper_ids ?? [])
  const rated = new Set(Object.keys(ratings))
  const candidates = MOCK_PAPERS.filter(
    (paper) => !rated.has(paper.id) && !asked.has(paper.id),
  )
  const affinity = affinityMap(ratings)
  const seed = `${user.id}:${Object.keys(ratings).sort().join(',')}`

  const selected: MockPaper[] = []
  const pool = [...candidates]
  const categoryCount = new Map<string, number>()

  while (selected.length < MAX_RESULTS && pool.length > 0) {
    let bestIndex = 0
    let bestValue = Number.NEGATIVE_INFINITY
    pool.forEach((paper, index) => {
      const redundancy =
        paper.categories.reduce(
          (total, category) => total + (categoryCount.get(category) ?? 0),
          0,
        ) * 0.09
      const value = baseScore(paper, affinity, seed) - redundancy
      if (value > bestValue) {
        bestValue = value
        bestIndex = index
      }
    })
    const [paper] = pool.splice(bestIndex, 1)
    if (!paper) break
    selected.push(paper)
    for (const category of paper.categories) {
      categoryCount.set(category, (categoryCount.get(category) ?? 0) + 1)
    }
  }

  const items = selected.map((paper, index) => ({
    paper: toPaper(paper, ratings),
    rank: index + 1,
    score: Math.max(0, Math.min(1, baseScore(paper, affinity, seed))),
    explanation: explainRecommendation(paper, affinity, ratings),
    model_version: MODEL_VERSION,
  }))

  return {
    items,
    page: 1,
    limit: MAX_RESULTS,
    total: candidates.length,
  }
}

function searchScore(paper: MockPaper, q: string) {
  if (!q) return popularityNorm(paper)
  const terms = q.split(/\s+/).filter(Boolean)
  const title = paper.title.toLowerCase()
  const abstract = paper.abstract.toLowerCase()
  const authors = paper.authors.join(' ').toLowerCase()
  const categories = paper.categories.join(' ').toLowerCase()

  let score = 0
  for (const term of terms) {
    if (title.includes(term)) score += 4
    if (authors.includes(term)) score += 2.5
    if (abstract.includes(term)) score += 1.5
    if (categories.includes(term)) score += 2
  }
  return score + popularityNorm(paper) * 0.15
}

async function listPapers(query: PaperQuery = {}): Promise<Page<Paper>> {
  requireUser()
  await delay(200)
  const q = (query.q ?? '').trim().toLowerCase()
  const category = (query.category ?? '').trim()
  const sort = query.sort ?? 'relevance'
  const page = Math.max(1, Math.floor(query.page ?? 1))
  const limit = Math.min(50, Math.max(1, Math.floor(query.limit ?? 20)))
  const terms = q.split(/\s+/).filter(Boolean)

  const filtered = MOCK_PAPERS.filter((paper) => {
    if (category && !paper.categories.includes(category)) return false
    if (terms.length === 0) return true
    const haystack =
      `${paper.title} ${paper.abstract} ${paper.authors.join(' ')} ${paper.categories.join(' ')}`.toLowerCase()
    return terms.every((term) => haystack.includes(term))
  }).sort((left, right) => {
    if (sort === 'title') return left.title.localeCompare(right.title)
    if (sort === 'recent') {
      return right.published_at.localeCompare(left.published_at)
    }
    return searchScore(right, q) - searchScore(left, q)
  })

  const ratings = readRatings()
  const favorites = readFavorites()
  const start = (page - 1) * limit

  return {
    items: filtered
      .slice(start, start + limit)
      .map((paper) => toPaper(paper, ratings, favorites)),
    page,
    limit,
    total: filtered.length,
  }
}

async function listCategories(): Promise<string[]> {
  requireUser()
  await delay(80)
  return [...new Set(MOCK_PAPERS.flatMap((paper) => paper.categories))].sort()
}

async function getPaper(id: string): Promise<Paper> {
  requireUser()
  await delay(160)
  const paper = MOCK_PAPERS.find((candidate) => candidate.id === id)
  if (!paper) {
    throw new ApiError('NOT_FOUND', 404, 'Article introuvable.')
  }
  return toPaper(paper)
}

async function ratePaper(
  id: string,
  value: RatingValue | null,
): Promise<RatingResult> {
  requireUser()
  await delay(140)
  const paper = MOCK_PAPERS.find((candidate) => candidate.id === id)
  if (!paper) {
    throw new ApiError('NOT_FOUND', 404, 'Article introuvable.')
  }
  const ratings = readRatings()
  if (value) {
    ratings[id] = value
  } else {
    delete ratings[id]
  }
  writeRatings(ratings)
  return { paper_id: id, value }
}

function favoriteResult(id: string, isFavorite: boolean): FavoriteResult {
  return { paper_id: id, is_favorite: isFavorite }
}

async function listFavorites(): Promise<Page<Paper>> {
  requireUser()
  await delay(160)
  const ratings = readRatings()
  const favorites = readFavorites()
  const items = favorites
    .map((id) => MOCK_PAPERS.find((paper) => paper.id === id))
    .filter((paper): paper is MockPaper => Boolean(paper))
    .map((paper) => toPaper(paper, ratings, favorites))

  return { items, page: 1, limit: 50, total: items.length }
}

function addFavorite(id: string): Promise<FavoriteResult> {
  return serialized(async () => {
    requireUser()
    await delay(120)
    if (!MOCK_PAPERS.some((paper) => paper.id === id)) {
      throw new ApiError('NOT_FOUND', 404, 'Article introuvable.')
    }
    const favorites = readFavorites()
    if (!favorites.includes(id)) {
      writeFavorites([...favorites, id])
    }
    return favoriteResult(id, true)
  })
}

function removeFavorite(id: string): Promise<FavoriteResult> {
  return serialized(async () => {
    requireUser()
    await delay(120)
    writeFavorites(readFavorites().filter((favorite) => favorite !== id))
    return favoriteResult(id, false)
  })
}

async function getProfile(): Promise<ProfileSummary> {
  requireUser()
  await delay(100)
  const ratings = readRatings()
  return {
    interests: topCategories(ratings),
    model_version: MODEL_VERSION,
  }
}

async function listRatingHistory(): Promise<Page<RatingEntry>> {
  requireUser()
  await delay(140)
  const ratings = readRatings()
  const favorites = readFavorites()
  const items = Object.entries(ratings)
    .map(([id, value]) => {
      const paper = MOCK_PAPERS.find((candidate) => candidate.id === id)
      return paper ? { paper: toPaper(paper, ratings, favorites), value } : null
    })
    .filter((entry): entry is RatingEntry => entry !== null)

  return { items, page: 1, limit: 50, total: items.length }
}

async function listExperiments(): Promise<Page<ExperimentRun>> {
  const user = requireUser()
  await delay(220)
  if (user.role !== 'admin') {
    throw new ApiError(
      'FORBIDDEN',
      403,
      'Accès réservé aux administrateurs.',
    )
  }
  // Aucun run réel n'est publié pour le prototype frontend : on ne fabrique
  // aucun chiffre. Le backend remplacera cette page vide par les résultats
  // issus de experiments/results.
  return { items: [], page: 1, limit: 20, total: 0 }
}

function clearUserData(user: User) {
  remove(`${STORAGE.ratings}:${user.email}`)
  remove(`${STORAGE.onboarding}:${user.email}`)
  remove(`${STORAGE.favorites}:${user.email}`)
}

function resetDemo() {
  if (!hasStorage()) return
  for (const key of Object.keys(window.localStorage)) {
    if (key.startsWith('spr.mock.')) remove(key)
  }
}

export const mockApi = {
  auth: {
    me,
    login,
    register,
    logout,
    deleteAccount,
  },
  onboarding: {
    current: currentOnboarding,
    start: startOnboarding,
    next: nextQuestion,
    answer: answerQuestion,
    complete: completeOnboarding,
  },
  papers: {
    list: listPapers,
    categories: listCategories,
    get: getPaper,
    rate: ratePaper,
  },
  favorites: {
    list: listFavorites,
    add: addFavorite,
    remove: removeFavorite,
  },
  recommendations: {
    list: listRecommendations,
  },
  profile: {
    get: getProfile,
    history: listRatingHistory,
  },
  admin: {
    experiments: listExperiments,
  },
  reset: resetDemo,
}
