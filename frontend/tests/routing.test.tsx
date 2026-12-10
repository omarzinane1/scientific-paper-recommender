import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import App from '@/App'
import { AuthProvider } from '@/features/auth/AuthProvider'
import { makeUser, seedUser } from './helpers'

function renderApp(route: string) {
  return render(
    <MemoryRouter initialEntries={[route]}>
      <AuthProvider>
        <App />
      </AuthProvider>
    </MemoryRouter>,
  )
}

describe('public routes', () => {
  it('serves the landing page to a guest', async () => {
    renderApp('/')

    expect(
      await screen.findByRole('heading', {
        name: 'Trouvez les articles qui comptent, sans historique.',
      }),
    ).toBeInTheDocument()
    const startLinks = screen.getAllByRole('link', {
      name: /Commencer le parcours/,
    })
    expect(startLinks[0]).toHaveAttribute('href', '/register')
    expect(
      screen.getByRole('link', { name: 'J’ai déjà un compte' }),
    ).toHaveAttribute('href', '/login')
  })

  it('routes a guest to the login page for a protected page', async () => {
    renderApp('/app/papers')

    expect(
      await screen.findByRole('heading', { name: 'Se connecter' }),
    ).toBeInTheDocument()
  })

  it('renders the not-found page for an unknown route', async () => {
    renderApp('/unknown')

    expect(
      await screen.findByRole('heading', { name: 'Cette page n’existe pas' }),
    ).toBeInTheDocument()
  })
})

describe('authenticated routes', () => {
  it('sends a new account to the questionnaire from the landing page', async () => {
    seedUser(makeUser({ onboarding_completed: false }))
    renderApp('/')

    const startLinks = await screen.findAllByRole('link', {
      name: /Ouvrir mon espace/,
    })
    expect(startLinks[0]).toHaveAttribute('href', '/onboarding')
  })

  it('redirects a regular user away from the admin area', async () => {
    seedUser(makeUser({ role: 'user' }))
    renderApp('/admin/experiments')

    expect(
      await screen.findByText('Sélection personnalisée'),
    ).toBeInTheDocument()
  })

  it('serves the admin area to an admin account', async () => {
    seedUser(makeUser({ role: 'admin', email: 'admin@research.dev' }))
    renderApp('/admin/experiments')

    expect(
      await screen.findByRole('heading', { name: 'Résultats expérimentaux' }),
    ).toBeInTheDocument()
    expect(
      await screen.findByRole('heading', {
        name: 'Aucun run expérimental publié',
      }),
    ).toBeInTheDocument()
  })

  it('redirects an authenticated user away from the login page', async () => {
    seedUser()
    renderApp('/login')

    expect(
      await screen.findByText('Sélection personnalisée'),
    ).toBeInTheDocument()
  })
})
