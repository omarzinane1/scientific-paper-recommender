import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { Route, Routes } from 'react-router-dom'
import { FavoritesPage } from '@/pages/favorites/FavoritesPage'
import { PaperDetailPage } from '@/pages/papers/PaperDetailPage'
import { PapersPage } from '@/pages/papers/PapersPage'
import { RecommendationsPage } from '@/pages/dashboard/RecommendationsPage'
import { api } from '@/services/api'
import { demoUser, renderWithAuth, seedFavorites, seedUser } from './helpers'

function DiscoveryHarness() {
  return (
    <Routes>
      <Route path="/app/recommendations" element={<RecommendationsPage />} />
      <Route path="/app/papers" element={<PapersPage />} />
      <Route path="/app/papers/:id" element={<PaperDetailPage />} />
      <Route path="/app/favorites" element={<FavoritesPage />} />
      <Route path="/onboarding" element={<h1>Questionnaire</h1>} />
    </Routes>
  )
}

function renderPage(path: string) {
  seedUser()
  return renderWithAuth(<DiscoveryHarness />, { route: path })
}

describe('RecommendationsPage', () => {
  it('renders ten ranked articles with an explanation', async () => {
    renderPage('/app/recommendations')

    expect(
      await screen.findByText(/10 article\(s\) classés/),
    ).toBeInTheDocument()
    expect(screen.getAllByText('Indice de classement')).toHaveLength(10)
    expect(
      screen.getAllByText(/Sélection de démonstration fondée sur la popularité/),
    ).toHaveLength(10)
  })

  it('shows the empty state when no article is available', async () => {
    vi.spyOn(api.recommendations, 'list').mockResolvedValue({
      items: [],
      page: 1,
      limit: 10,
      total: 0,
    })
    renderPage('/app/recommendations')

    expect(
      await screen.findByRole('heading', {
        name: 'Aucune recommandation pour le moment',
      }),
    ).toBeInTheDocument()
  })

  it('retries after a loading error', async () => {
    const user = userEvent.setup()
    const list = vi
      .spyOn(api.recommendations, 'list')
      .mockRejectedValue(new Error('API hors ligne.'))
    renderPage('/app/recommendations')

    expect(
      await screen.findByRole('heading', {
        name: 'La sélection n’a pas pu être chargée.',
      }),
    ).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Réessayer' }))
    await waitFor(() => expect(list).toHaveBeenCalledTimes(2))
  })

  it('sends a rating from the card', async () => {
    const user = userEvent.setup()
    const rate = vi.spyOn(api.papers, 'rate').mockResolvedValue({
      paper_id: 'any',
      value: 'like',
    })
    renderPage('/app/recommendations')

    const buttons = await screen.findAllByRole('button', { name: 'Pertinent' })
    await user.click(buttons[0]!)

    await waitFor(() =>
      expect(rate).toHaveBeenCalledWith(expect.any(String), 'like'),
    )
    expect(await screen.findByText('Avis enregistré')).toBeInTheDocument()
  })
})

describe('PapersPage', () => {
  it('loads the first page of the catalogue', async () => {
    renderPage('/app/papers')

    expect(await screen.findByText('26 article(s)')).toBeInTheDocument()
    expect(
      screen.getAllByRole('button', { name: 'Pertinent' }),
    ).toHaveLength(20)
    expect(screen.getByText('Page 1 sur 2')).toBeInTheDocument()
  })

  it('filters by category', async () => {
    const user = userEvent.setup()
    renderPage('/app/papers')

    await screen.findByText('26 article(s)')
    await user.selectOptions(screen.getByLabelText('Catégorie'), 'cs.IR')

    expect(await screen.findByText('5 article(s)')).toBeInTheDocument()
  })

  it('searches the catalogue', async () => {
    const user = userEvent.setup()
    renderPage('/app/papers')

    await screen.findByText('26 article(s)')
    await user.type(
      screen.getByLabelText('Rechercher dans le catalogue'),
      'BERT',
    )
    await user.click(screen.getByRole('button', { name: 'Rechercher' }))

    expect(await screen.findByText('1 article(s)')).toBeInTheDocument()
    expect(
      screen.getByRole('heading', { name: /BERT: Pre-training/ }),
    ).toBeInTheDocument()
    expect(
      screen.queryByRole('heading', { name: 'Attention Is All You Need' }),
    ).not.toBeInTheDocument()
  })

  it('shows an empty state for a query without matches', async () => {
    renderPage('/app/papers?q=zzzzzz')

    expect(
      await screen.findByRole('heading', { name: 'Aucun article ne correspond' }),
    ).toBeInTheDocument()
  })

  it('moves to the next page', async () => {
    const user = userEvent.setup()
    renderPage('/app/papers')

    await screen.findByText('Page 1 sur 2')
    await user.click(screen.getByRole('button', { name: 'Suivant' }))

    expect(await screen.findByText('Page 2 sur 2')).toBeInTheDocument()
    expect(
      screen.getAllByRole('button', { name: 'Pertinent' }),
    ).toHaveLength(6)
  })
})

describe('PaperDetailPage', () => {
  it('shows the article and stores a rating', async () => {
    const user = userEvent.setup()
    const rate = vi.spyOn(api.papers, 'rate').mockResolvedValue({
      paper_id: '1706.03762',
      value: 'like',
    })
    renderPage('/app/papers/1706.03762')

    expect(
      await screen.findByRole('heading', { name: 'Attention Is All You Need' }),
    ).toBeInTheDocument()
    expect(screen.getByText(/The dominant sequence transduction/)).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Pertinent' }))

    expect(await screen.findByText('Avis enregistré')).toBeInTheDocument()
    expect(rate).toHaveBeenCalledWith('1706.03762', 'like')
  })

  it('adds and removes the article from favorites', async () => {
    const user = userEvent.setup()
    renderPage('/app/papers/1706.03762')

    await screen.findByRole('heading', { name: 'Attention Is All You Need' })
    await user.click(screen.getByRole('button', { name: 'Ajouter aux favoris' }))

    expect(
      await screen.findByRole('button', { name: 'Retirer des favoris' }),
    ).toBeInTheDocument()
  })

  it('reports an unknown article without a retry action', async () => {
    renderPage('/app/papers/unknown')

    expect(
      await screen.findByRole('heading', { name: 'Cet article est introuvable.' }),
    ).toBeInTheDocument()
    expect(
      screen.queryByRole('button', { name: 'Réessayer' }),
    ).not.toBeInTheDocument()
  })
})

describe('FavoritesPage', () => {
  it('shows the empty state without saved articles', async () => {
    renderPage('/app/favorites')

    expect(
      await screen.findByRole('heading', { name: 'Aucun favori pour le moment' }),
    ).toBeInTheDocument()
  })

  it('lists saved articles and removes one', async () => {
    const user = userEvent.setup()
    seedUser()
    seedFavorites(demoUser.email, ['1706.03762'])
    renderWithAuth(<DiscoveryHarness />, {
      route: '/app/favorites',
    })

    expect(
      await screen.findByRole('heading', { name: 'Attention Is All You Need' }),
    ).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Retirer des favoris' }))

    expect(
      await screen.findByRole('heading', { name: 'Aucun favori pour le moment' }),
    ).toBeInTheDocument()
  })

  it('shows a retryable error', async () => {
    vi.spyOn(api.favorites, 'list').mockRejectedValue(new Error('Stockage bloqué.'))
    renderPage('/app/favorites')

    const alert = await screen.findByRole('alert')
    expect(
      within(alert).getByRole('heading', {
        name: 'Les favoris n’ont pas pu être chargés.',
      }),
    ).toBeInTheDocument()
    expect(within(alert).getByText('Stockage bloqué.')).toBeInTheDocument()
  })
})
