import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { Route, Routes } from 'react-router-dom'
import { LoginPage } from '@/pages/auth/LoginPage'
import { RegisterPage } from '@/pages/auth/RegisterPage'
import { ApiError } from '@/services/api'
import { makeAuth, makeUser, renderWithAuth } from './helpers'

function LoginHarness() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<h1>Créer un compte</h1>} />
      <Route path="/onboarding" element={<h1>Questionnaire</h1>} />
      <Route path="/app/recommendations" element={<h1>Recommandations</h1>} />
    </Routes>
  )
}

function RegisterHarness() {
  return (
    <Routes>
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/login" element={<h1>Se connecter</h1>} />
      <Route path="/onboarding" element={<h1>Questionnaire</h1>} />
      <Route path="/app/recommendations" element={<h1>Recommandations</h1>} />
    </Routes>
  )
}

describe('LoginPage', () => {
  it('shows validation errors for empty fields', async () => {
    const user = userEvent.setup()
    renderWithAuth(<LoginHarness />, {
      route: '/login',
      auth: makeAuth({ user: null }),
    })

    await user.click(screen.getByRole('button', { name: 'Se connecter' }))

    expect(await screen.findByText('Email requis.')).toBeInTheDocument()
    expect(screen.getByText('Mot de passe requis.')).toBeInTheDocument()
  })

  it('fills the demo form and redirects to onboarding', async () => {
    const user = userEvent.setup()
    const login = vi.fn(async () => makeUser({ onboarding_completed: false }))
    renderWithAuth(<LoginHarness />, {
      route: '/login',
      auth: makeAuth({ user: null, login }),
    })

    await user.click(screen.getByRole('button', { name: 'Remplir le formulaire' }))
    await user.click(screen.getByRole('button', { name: 'Se connecter' }))

    expect(await screen.findByRole('heading', { name: 'Questionnaire' })).toBeInTheDocument()
    expect(login).toHaveBeenCalledWith('demo@research.dev', 'demo-password-123')
  })

  it('redirects an authenticated user to recommendations', async () => {
    renderWithAuth(<LoginHarness />, { route: '/login' })

    expect(
      await screen.findByRole('heading', { name: 'Recommandations' }),
    ).toBeInTheDocument()
  })

  it('shows the API error message', async () => {
    const user = userEvent.setup()
    const login = vi.fn(async () => {
      throw new ApiError('UNAUTHENTICATED', 401, 'Identifiants invalides.')
    })
    renderWithAuth(<LoginHarness />, {
      route: '/login',
      auth: makeAuth({ user: null, login }),
    })

    await user.click(screen.getByRole('button', { name: 'Remplir le formulaire' }))
    await user.click(screen.getByRole('button', { name: 'Se connecter' }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Identifiants invalides.',
    )
  })
})

describe('RegisterPage', () => {
  it('reports every invalid field', async () => {
    const user = userEvent.setup()
    renderWithAuth(<RegisterHarness />, {
      route: '/register',
      auth: makeAuth({ user: null }),
    })

    await user.click(screen.getByRole('button', { name: 'Créer mon compte' }))

    expect(
      await screen.findByText('Indiquez au moins 2 caractères.'),
    ).toBeInTheDocument()
    expect(screen.getByText('Format d’email invalide.')).toBeInTheDocument()
    expect(
      screen.getByText('Le mot de passe doit contenir au moins 12 caractères.'),
    ).toBeInTheDocument()
    expect(
      screen.getByText('Le consentement est nécessaire pour continuer.'),
    ).toBeInTheDocument()
  })

  it('submits a valid registration and redirects to onboarding', async () => {
    const user = userEvent.setup()
    const register = vi.fn(async () => makeUser({ onboarding_completed: false }))
    renderWithAuth(<RegisterHarness />, {
      route: '/register',
      auth: makeAuth({ user: null, register }),
    })

    await user.type(screen.getByLabelText('Nom affiché'), 'Camille Martin')
    await user.type(screen.getByLabelText('Email'), 'camille@example.fr')
    await user.type(screen.getByLabelText('Mot de passe'), 'mot-de-passe-123')
    await user.click(
      screen.getByLabelText(/J’accepte la notice de confidentialité/),
    )
    await user.click(screen.getByRole('button', { name: 'Créer mon compte' }))

    expect(
      await screen.findByRole('heading', { name: 'Questionnaire' }),
    ).toBeInTheDocument()
    expect(register).toHaveBeenCalledWith(
      'Camille Martin',
      'camille@example.fr',
      'mot-de-passe-123',
    )
  })

  it('redirects an authenticated user to recommendations', async () => {
    renderWithAuth(<RegisterHarness />, { route: '/register' })

    expect(
      await screen.findByRole('heading', { name: 'Recommandations' }),
    ).toBeInTheDocument()
  })
})
