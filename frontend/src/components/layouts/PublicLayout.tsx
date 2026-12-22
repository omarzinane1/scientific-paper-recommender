import { Link, Outlet } from 'react-router-dom'
import { Logo } from '@/components/common/Logo'
import { Button } from '@/components/ui/button'
import { useAuth } from '@/features/auth/auth-context'
import { isMockMode } from '@/services/api'

export function PublicLayout() {
  const { user } = useAuth()

  return (
    <div className="flex min-h-svh flex-col">
      <header className="border-b border-border/80 bg-background/80 backdrop-blur">
        <div className="mx-auto flex w-full max-w-6xl items-center justify-between gap-4 px-5 py-4 sm:px-6">
          <Logo />
          <nav className="flex items-center gap-1 sm:gap-2" aria-label="Navigation principale">
            {user ? (
              <Button asChild size="sm">
                <Link
                  to={
                    user.onboarding_completed
                      ? '/app/recommendations'
                      : '/onboarding'
                  }
                >
                  Mon espace
                </Link>
              </Button>
            ) : (
              <>
                <Button asChild variant="ghost" size="sm">
                  <Link to="/login">Se connecter</Link>
                </Button>
                <Button asChild size="sm">
                  <Link to="/register">Créer un compte</Link>
                </Button>
              </>
            )}
          </nav>
        </div>
      </header>

      <div className="flex-1">
        <Outlet />
      </div>

      <footer className="border-t border-border/80">
        <div className="mx-auto flex w-full max-w-6xl flex-col gap-2 px-5 py-6 text-xs text-muted-foreground sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <p>Research Discovery · Prototype académique · Master IAII</p>
          <p>
            {isMockMode
              ? "Données de démonstration · scores mock-v1 · aucun résultat expérimental affiché"
              : "Catalogue scientifique · recommandation personnalisée"}
          </p>
        </div>
      </footer>
    </div>
  )
}
