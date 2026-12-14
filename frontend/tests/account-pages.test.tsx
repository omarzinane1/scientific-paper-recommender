import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { Route, Routes } from 'react-router-dom'
import { AdminExperimentsPage } from '@/pages/admin/AdminExperimentsPage'
import { ProfilePage } from '@/pages/profile/ProfilePage'
import { api } from '@/services/api'
import {
  demoUser,
  makeAuth,
  makeUser,
  renderWithAuth,
  seedRatings,
  seedUser,
} from './helpers'

function ProfileHarness() {
  return (
    <Routes>
      <Route path="/app/profile" element={<ProfilePage />} />
      <Route path="/" element={<h1>Accueil</h1>} />
      <Route path="/app/recommendations" element={<h1>Recommandations</h1>} />
      <Route path="/app/favorites" element={<h1>Favoris</h1>} />
      <Route path="/onboarding" element={<h1>Questionnaire</h1>} />
    </Routes>
  )
}

function AdminHarness() {
  return (
    <Routes>
      <Route path="/admin/experiments" element={<AdminExperimentsPage />} />
    </Routes>
  )
}

describe('ProfilePage', () => {
  it('shows the account, derived interests and rating history', async () => {
    seedUser()
    seedRatings(demoUser.email, { '1706.03762': 'like' })
    renderWithAuth(<ProfileHarness />, { route: '/app/profile' })

    expect(await screen.findByText('Demo User')).toBeInTheDocument()
    expect(screen.getByText('demo@research.dev')).toBeInTheDocument()
    expect(screen.getByText('Questionnaire initial terminé.')).toBeInTheDocument()
    expect(await screen.findByText('1 évaluation(s)')).toBeInTheDocument()

    const interests = await screen.findByRole('list', {
      name: 'Intérêts dérivés',
    })
    expect(within(interests).getByText('cs.CL')).toBeInTheDocument()
    expect(within(interests).getByText('cs.LG')).toBeInTheDocument()

    const history = screen.getByRole('list', {
      name: 'Évaluations enregistrées',
    })
    expect(
      within(history).getByRole('link', { name: 'Attention Is All You Need' }),
    ).toBeInTheDocument()
    expect(within(history).getByText('Pertinent')).toBeInTheDocument()
  })

  it('logs out and returns home', async () => {
    const user = userEvent.setup()
    const logout = vi.fn(async () => {})
    seedUser()
    renderWithAuth(<ProfileHarness />, {
      route: '/app/profile',
      auth: makeAuth({ logout }),
    })

    await user.click(await screen.findByRole('button', { name: 'Se déconnecter' }))

    expect(await screen.findByRole('heading', { name: 'Accueil' })).toBeInTheDocument()
    expect(logout).toHaveBeenCalled()
  })

  it('requires the password before deleting the account', async () => {
    const user = userEvent.setup()
    const deleteAccount = vi.fn(async () => {})
    seedUser()
    renderWithAuth(<ProfileHarness />, {
      route: '/app/profile',
      auth: makeAuth({ deleteAccount }),
    })

    await user.click(
      await screen.findByRole('button', { name: 'Supprimer mon compte' }),
    )
    await screen.findByRole('heading', { name: 'Supprimer le compte ?' })
    await user.click(
      screen.getByRole('button', { name: 'Supprimer définitivement' }),
    )

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Saisissez votre mot de passe pour confirmer.',
    )
    expect(deleteAccount).not.toHaveBeenCalled()

    await user.type(screen.getByLabelText('Mot de passe'), 'demo-password-123')
    await user.click(
      screen.getByRole('button', { name: 'Supprimer définitivement' }),
    )

    expect(await screen.findByRole('heading', { name: 'Accueil' })).toBeInTheDocument()
    expect(deleteAccount).toHaveBeenCalledWith('demo-password-123')
  })
})

describe('AdminExperimentsPage', () => {
  it('keeps the page empty when the backend exposes no run', async () => {
    seedUser(makeUser({ role: 'admin', email: 'admin@research.dev' }))
    renderWithAuth(<AdminHarness />, { route: '/admin/experiments' })

    expect(
      await screen.findByRole('heading', {
        name: 'Aucun run expérimental publié',
      }),
    ).toBeInTheDocument()
    expect(screen.getByText('Contenu prévu')).toBeInTheDocument()
  })

  it('renders exposed experiment runs', async () => {
    vi.spyOn(api.admin, 'experiments').mockResolvedValue({
      items: [
        {
          id: 'run-1',
          method: 'Hybrid AL',
          budget: 5,
          metrics: { ndcg: 0.51 },
          model_version: 'hybrid-v1',
          created_at: '2026-01-02T10:00:00Z',
        },
      ],
      page: 1,
      limit: 20,
      total: 1,
    })
    seedUser(makeUser({ role: 'admin', email: 'admin@research.dev' }))
    renderWithAuth(<AdminHarness />, { route: '/admin/experiments' })

    expect(
      await screen.findByRole('cell', { name: 'Hybrid AL' }),
    ).toBeInTheDocument()
    expect(screen.getByText('ndcg : 0.51')).toBeInTheDocument()
    expect(screen.getByText('hybrid-v1')).toBeInTheDocument()
  })

  it('shows a retryable loading error', async () => {
    vi.spyOn(api.admin, 'experiments').mockRejectedValue(
      new Error('Accès refusé.'),
    )
    seedUser(makeUser({ role: 'admin', email: 'admin@research.dev' }))
    renderWithAuth(<AdminHarness />, { route: '/admin/experiments' })

    expect(
      await screen.findByRole('heading', {
        name: 'Les résultats n’ont pas pu être chargés.',
      }),
    ).toBeInTheDocument()
    expect(screen.getByText('Accès refusé.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Réessayer' })).toBeInTheDocument()
  })
})
