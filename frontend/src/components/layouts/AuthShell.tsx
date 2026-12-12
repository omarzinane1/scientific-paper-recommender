import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'

export function AuthShell({
  title,
  description,
  children,
  footer,
}: {
  title: string
  description: string
  children: ReactNode
  footer?: ReactNode
}) {
  return (
    <div className="grid min-h-svh lg:grid-cols-[0.9fr_1.1fr]">
      <aside className="relative hidden flex-col justify-between overflow-hidden bg-primary px-12 py-12 text-primary-foreground lg:flex">
        <div>
          <Link to="/" className="font-serif text-xl">
            Research Discovery
          </Link>
          <p className="mt-2 max-w-xs text-sm leading-6 text-primary-foreground/70">
            Recommandation d’articles scientifiques pour utilisateurs en
            démarrage à froid.
          </p>
        </div>

        <blockquote className="max-w-md border-l border-primary-foreground/25 pl-6">
          <p className="font-serif text-3xl leading-tight">
            Un bon questionnaire ne demande pas tout. Il demande la bonne
            question.
          </p>
          <footer className="mt-4 text-sm text-primary-foreground/70">
            Principe du prototype
          </footer>
        </blockquote>

        <ol className="space-y-3 text-sm text-primary-foreground/80">
          <li className="flex gap-3">
            <span className="font-serif">01</span>
            Quelques articles à évaluer.
          </li>
          <li className="flex gap-3">
            <span className="font-serif">02</span>
            Un profil qui se précise.
          </li>
          <li className="flex gap-3">
            <span className="font-serif">03</span>
            Une sélection personnalisée.
          </li>
        </ol>
      </aside>

      <main className="flex items-center justify-center px-5 py-10 sm:px-8">
        <div className="w-full max-w-md">
          <Link
            to="/"
            className="inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground"
          >
            ← Retour à l’accueil
          </Link>
          <h1 className="mt-6 font-serif text-3xl sm:text-4xl">{title}</h1>
          <p className="mt-3 text-sm leading-6 text-muted-foreground">
            {description}
          </p>
          <div className="mt-8">{children}</div>
          {footer && (
            <div className="mt-6 text-sm text-muted-foreground">{footer}</div>
          )}
        </div>
      </main>
    </div>
  )
}
