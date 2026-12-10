import { describe, expect, it } from 'vitest'
import { api } from '@/services/api'
import { MOCK_PAPERS } from '@/mocks/papers'
import { makeUser, seedUser } from './helpers'

function signIn(email = 'demo@research.dev', role: 'user' | 'admin' = 'user') {
  seedUser(makeUser({ email, role }))
}

function paperWithCategory(category: string) {
  const paper = MOCK_PAPERS.find((candidate) =>
    candidate.categories.includes(category),
  )
  if (!paper) throw new Error(`No mock paper in ${category}`)
  return paper
}

describe('auth', () => {
  it('rejects empty credentials', async () => {
    await expect(api.auth.login('  ', '')).rejects.toMatchObject({
      code: 'VALIDATION_ERROR',
      status: 422,
      fields: {
        email: 'Email requis.',
        password: 'Mot de passe requis.',
      },
    })
  })

  it('normalizes the email and grants the admin role to admin@ addresses', async () => {
    const user = await api.auth.login(' Admin@Research.dev ', 'secret')

    expect(user).toMatchObject({
      email: 'admin@research.dev',
      display_name: 'Admin',
      role: 'admin',
      onboarding_completed: false,
    })
    expect(await api.auth.me()).toEqual(user)
  })

  it('keeps the existing profile on repeated login', async () => {
    signIn()
    await api.onboarding.start(0)
    const user = await api.auth.login('demo@research.dev', 'secret')

    expect(user.onboarding_completed).toBe(true)
  })

  it('reports every invalid registration field', async () => {
    await expect(api.auth.register('A', 'bad', 'short')).rejects.toMatchObject({
      code: 'VALIDATION_ERROR',
      fields: {
        display_name: 'Indiquez au moins 2 caractères.',
        email: 'Format d’email invalide.',
        password: 'Le mot de passe doit contenir au moins 12 caractères.',
      },
    })
  })

  it('creates a local account', async () => {
    const user = await api.auth.register(
      '  Camille Martin ',
      'Camille@Example.fr',
      'mot-de-passe-123',
    )

    expect(user).toMatchObject({
      email: 'camille@example.fr',
      display_name: 'Camille Martin',
      role: 'user',
    })
    expect(await api.auth.me()).toEqual(user)
  })

  it('clears the session and the account data on delete', async () => {
    signIn()
    await api.papers.rate('1706.03762', 'like')
    await api.favorites.add('1706.03762')
    await api.onboarding.start(3)
    await api.auth.deleteAccount()

    expect(await api.auth.me()).toBeNull()
    expect(
      Object.keys(window.localStorage).filter((key) =>
        key.startsWith('spr.mock.'),
      ),
    ).toEqual([])
  })
})

describe('onboarding', () => {
  it('runs a full session and records ratings only for real answers', async () => {
    signIn()
    const started = await api.onboarding.start(3)

    expect(started).toMatchObject({
      status: 'active',
      budget: 3,
      can_finish: true,
      asked_count: 0,
    })

    const first = await api.onboarding.next(started.id)
    expect(first.question?.position).toBe(1)
    const liked = await api.onboarding.answer(
      started.id,
      first.question!.id,
      'like',
    )
    expect(liked.session).toMatchObject({ answered_count: 1, usable_count: 1 })

    const second = await api.onboarding.next(started.id)
    const skipped = await api.onboarding.answer(
      started.id,
      second.question!.id,
      'skip',
    )
    expect(skipped.session).toMatchObject({
      answered_count: 2,
      usable_count: 1,
    })

    const third = await api.onboarding.next(started.id)
    const disliked = await api.onboarding.answer(
      started.id,
      third.question!.id,
      'dislike',
    )
    expect(disliked.session).toMatchObject({
      answered_count: 3,
      usable_count: 2,
    })

    expect((await api.onboarding.next(started.id)).question).toBeNull()
    const completed = await api.onboarding.complete(started.id)
    expect(completed.status).toBe('completed')
    expect((await api.auth.me())?.onboarding_completed).toBe(true)
  })

  it('completes immediately with a zero budget', async () => {
    signIn()
    const session = await api.onboarding.start(0)

    expect(session).toMatchObject({
      status: 'completed',
      budget: 0,
      can_finish: false,
    })
    expect((await api.auth.me())?.onboarding_completed).toBe(true)
    expect((await api.onboarding.current())?.status).toBe('completed')
  })

  it('rejects an unsupported budget', async () => {
    signIn()
    await expect(api.onboarding.start(4)).rejects.toMatchObject({
      code: 'VALIDATION_ERROR',
      status: 422,
    })
  })

  it('returns the pending question without consuming the budget twice', async () => {
    signIn()
    const session = await api.onboarding.start(3)
    const first = await api.onboarding.next(session.id)
    const again = await api.onboarding.next(session.id)

    expect(again.question?.id).toBe(first.question?.id)
    expect(again.session.asked_count).toBe(1)
  })

  it('rejects answers for a completed session', async () => {
    signIn()
    const session = await api.onboarding.start(3)
    const question = await api.onboarding.next(session.id)
    await api.onboarding.complete(session.id)

    await expect(
      api.onboarding.answer(session.id, question.question!.id, 'like'),
    ).rejects.toMatchObject({ code: 'CONFLICT', status: 409 })
  })
})

describe('papers', () => {
  it('requires a session', async () => {
    await expect(api.papers.list()).rejects.toMatchObject({
      code: 'UNAUTHENTICATED',
      status: 401,
    })
  })

  it('searches titles, authors and abstracts', async () => {
    signIn()
    const page = await api.papers.list({ q: 'bert' })

    expect(page.total).toBeGreaterThan(0)
    expect(page.items.some((paper) => paper.title.includes('BERT'))).toBe(true)
  })

  it('filters by category', async () => {
    signIn()
    const page = await api.papers.list({ category: 'cs.IR', limit: 50 })

    expect(page.total).toBe(5)
    expect(
      page.items.every((paper) => paper.categories.includes('cs.IR')),
    ).toBe(true)
  })

  it('sorts by title and by publication date', async () => {
    signIn()
    const byTitle = await api.papers.list({ sort: 'title', limit: 50 })
    const titles = byTitle.items.map((paper) => paper.title)
    expect(titles).toEqual([...titles].sort((left, right) => left.localeCompare(right)))

    const byDate = await api.papers.list({ sort: 'recent', limit: 50 })
    const dates = byDate.items.map((paper) => paper.published_at)
    expect(dates).toEqual([...dates].sort((left, right) => right.localeCompare(left)))
  })

  it('paginates the catalogue', async () => {
    signIn()
    const first = await api.papers.list({ page: 1, limit: 20 })
    const second = await api.papers.list({ page: 2, limit: 20 })

    expect(first.items).toHaveLength(20)
    expect(first.total).toBe(26)
    expect(second.items).toHaveLength(6)
    expect(second.page).toBe(2)
  })

  it('lists the unique categories in alphabetical order', async () => {
    signIn()
    const categories = await api.papers.categories()

    expect(categories).toEqual([...categories].sort())
    expect(new Set(categories).size).toBe(categories.length)
    expect(categories).toContain('cs.IR')
  })

  it('stores and clears a rating', async () => {
    signIn()
    await api.papers.rate('1706.03762', 'like')

    let paper = await api.papers.get('1706.03762')
    expect(paper.my_rating).toBe('like')

    await api.papers.rate('1706.03762', null)
    paper = await api.papers.get('1706.03762')
    expect(paper.my_rating).toBeNull()
  })

  it('reports an unknown article', async () => {
    signIn()
    await expect(api.papers.get('unknown')).rejects.toMatchObject({
      code: 'NOT_FOUND',
      status: 404,
    })
  })
})

describe('favorites', () => {
  it('adds, lists and removes a favorite without duplicates', async () => {
    signIn()
    await api.favorites.add('1706.03762')
    await api.favorites.add('1706.03762')

    const page = await api.favorites.list()
    expect(page.total).toBe(1)
    expect(page.items[0]?.id).toBe('1706.03762')
    expect(page.items[0]?.is_favorite).toBe(true)

    const removed = await api.favorites.remove('1706.03762')
    expect(removed.is_favorite).toBe(false)
    expect((await api.favorites.list()).total).toBe(0)
  })

  it('rejects an unknown article', async () => {
    signIn()
    await expect(api.favorites.add('unknown')).rejects.toMatchObject({
      code: 'NOT_FOUND',
      status: 404,
    })
  })
})

describe('recommendations', () => {
  it('returns ten ranked candidates before any feedback', async () => {
    signIn()
    const page = await api.recommendations.list()

    expect(page.total).toBe(26)
    expect(page.items).toHaveLength(10)
    expect(page.items.map((item) => item.rank)).toEqual([
      1, 2, 3, 4, 5, 6, 7, 8, 9, 10,
    ])
    for (const item of page.items) {
      expect(item.score).toBeGreaterThanOrEqual(0)
      expect(item.score).toBeLessThanOrEqual(1)
      expect(item.model_version).toBe('mock-v1')
      expect(item.explanation).toContain('popularité')
    }
  })

  it('excludes rated and asked articles', async () => {
    signIn()
    await api.papers.rate('1706.03762', 'like')
    const page = await api.recommendations.list()

    expect(page.total).toBe(25)
    expect(page.items.some((item) => item.paper.id === '1706.03762')).toBe(false)
  })
})

describe('profile', () => {
  it('derives interests from likes only', async () => {
    signIn()
    const liked = paperWithCategory('cs.IR')
    const disliked = paperWithCategory('cs.CV')

    await api.papers.rate(liked.id, 'like')
    await api.papers.rate(disliked.id, 'dislike')

    const profile = await api.profile.get()
    expect(profile.interests).toContain('cs.IR')
    expect(profile.interests).not.toContain('cs.CV')
    expect(profile.model_version).toBe('mock-v1')

    const history = await api.profile.history()
    expect(history.total).toBe(2)
    expect(history.items.map((entry) => entry.value).sort()).toEqual([
      'dislike',
      'like',
    ])
  })

  it('returns no interests without ratings', async () => {
    signIn()
    expect((await api.profile.get()).interests).toEqual([])
  })
})

describe('admin experiments', () => {
  it('rejects a non-admin account', async () => {
    signIn()
    await expect(api.admin.experiments()).rejects.toMatchObject({
      code: 'FORBIDDEN',
      status: 403,
    })
  })

  it('returns an empty page for an admin account', async () => {
    signIn('admin@research.dev', 'admin')
    const page = await api.admin.experiments()

    expect(page).toEqual({ items: [], page: 1, limit: 20, total: 0 })
  })
})

describe('reset', () => {
  it('clears every demo key', async () => {
    signIn()
    await api.papers.rate('1706.03762', 'like')
    await api.favorites.add('1706.03762')
    await api.onboarding.start(3)

    api.reset()

    expect(await api.auth.me()).toBeNull()
    expect(
      Object.keys(window.localStorage).filter((key) =>
        key.startsWith('spr.mock.'),
      ),
    ).toEqual([])
  })
})
