import { Link } from 'react-router-dom'
import { Logo } from '@/components/common/Logo'
import { Button } from '@/components/ui/button'

export function NotFoundPage() {
  return (
    <div className="flex min-h-svh flex-col">
      <header className="border-b border-border/80">
        <div className="mx-auto flex w-full max-w-4xl items-center justify-between px-5 py-4 sm:px-6">
          <Logo />
          <Button asChild variant="ghost" size="sm">
            <Link to="/">Accueil</Link>
          </Button>
        </div>
      </header>

      <main className="mx-auto flex w-full max-w-2xl flex-1 flex-col justify-center px-5 py-16 sm:px-6">
        <p className="font-serif text-5xl text-accent">404</p>
        <h1 className="mt-4 font-serif text-3xl">Cette page n’existe pas</h1>
        <p className="mt-3 text-sm leading-6 text-muted-foreground">
          Le lien est peut-être incorrect, ou la page n’a pas encore été
          construite dans ce prototype.
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          <Button asChild>
            <Link to="/">Retour à l’accueil</Link>
          </Button>
          <Button asChild variant="outline">
            <Link to="/app/recommendations">Ouvrir mon espace</Link>
          </Button>
        </div>
      </main>
    </div>
  )
}
