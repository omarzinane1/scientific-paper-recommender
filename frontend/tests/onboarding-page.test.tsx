import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { Route, Routes } from 'react-router-dom'
import { OnboardingPage } from '@/pages/onboarding/OnboardingPage'
import { api } from '@/services/api'
import { makeAuth, makeUser, renderWithAuth, seedUser } from './helpers'

function OnboardingHarness() {
  return (
    <Routes>
      <Route path="/onboarding" element={<OnboardingPage />} />
      <Route path="/app/recommendations" element={<h1>Recommandations</h1>} />
    </Routes>
  )
}

function renderOnboarding(options: { refresh?: () => Promise<void> } = {}) {
  const user = makeUser({ onboarding_completed: false })
  seedUser(user)
  const auth = makeAuth({
    user,
    refresh: options.refresh ?? vi.fn(async () => {}),
  })
  return renderWithAuth(<OnboardingHarness />, { route: '/onboarding', auth })
}

describe('OnboardingPage', () => {
  it('starts a budgeted session and advances after an answer', async () => {
    const user = userEvent.setup()
    renderOnboarding()

    await user.click(await screen.findByRole('button', { name: /^3/ }))
    await user.click(
      screen.getByRole('button', { name: 'Commencer le questionnaire' }),
    )

    expect(await screen.findByText('Question 1 / 3')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Pertinent' }))

    expect(await screen.findByText('Question 2 / 3')).toBeInTheDocument()
    expect(
      screen.getByText('Préférence enregistrée. La sélection s’affine.'),
    ).toBeInTheDocument()
  })

  it('skips a question without turning it into a negative preference', async () => {
    const user = userEvent.setup()
    renderOnboarding()

    await user.click(await screen.findByRole('button', { name: /^3/ }))
    await user.click(
      screen.getByRole('button', { name: 'Commencer le questionnaire' }),
    )
    await screen.findByText('Question 1 / 3')
    await user.click(screen.getByRole('button', { name: 'Passer' }))

    expect(await screen.findByText('Question 2 / 3')).toBeInTheDocument()
    expect(
      screen.getByText('Question passée. Aucune préférence négative enregistrée.'),
    ).toBeInTheDocument()
  })

  it('finishes a zero-budget session and refreshes the profile', async () => {
    const user = userEvent.setup()
    const refresh = vi.fn(async () => {})
    renderOnboarding({ refresh })

    await user.click(await screen.findByRole('button', { name: /^0/ }))
    await user.click(
      screen.getByRole('button', { name: 'Voir mes recommandations' }),
    )

    expect(
      await screen.findByRole('heading', { name: 'Recommandations' }),
    ).toBeInTheDocument()
    expect(refresh).toHaveBeenCalled()
    expect((await api.auth.me())?.onboarding_completed).toBe(true)
  })

  it('shows the completed summary for a finished session', async () => {
    const completedUser = makeUser({ onboarding_completed: true })
    seedUser(completedUser)
    await api.onboarding.start(0)

    renderWithAuth(<OnboardingHarness />, {
      route: '/onboarding',
      auth: makeAuth({ user: completedUser }),
    })

    expect(
      await screen.findByRole('heading', { name: 'Questionnaire terminé' }),
    ).toBeInTheDocument()
    expect(screen.getByText(/Aucune réponse exploitable/)).toBeInTheDocument()
  })

  it('shows a retryable error when the session cannot load', async () => {
    vi.spyOn(api.onboarding, 'current').mockRejectedValue(
      new Error('Session indisponible.'),
    )
    renderOnboarding()

    expect(
      await screen.findByRole('heading', {
        name: 'Le questionnaire n’a pas pu être chargé.',
      }),
    ).toBeInTheDocument()
    expect(screen.getByText('Session indisponible.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Réessayer' })).toBeInTheDocument()
  })
})
