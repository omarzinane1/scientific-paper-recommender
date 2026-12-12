import { ArrowRight, BookOpen, Compass, ListChecks } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { useAuth } from '@/features/auth/auth-context'

const steps = [
  {
    title: 'Quelques articles à évaluer',
    text: 'Le prototype choisit une question à la fois. Vous répondez pertinent, non pertinent, ou vous passez.',
  },
  {
    title: 'Un profil qui se précise',
    text: 'Chaque avis ajuste un profil personnel. Un passage ne crée jamais de préférence négative.',
  },
  {
    title: 'Une sélection personnalisée',
    text: 'La liste finale classe les articles restants et affiche un indice de classement, pas une probabilité.',
  },
]

const principles = [
  {
    icon: ListChecks,
    title: 'Budget explicite',
    text: 'Le nombre de questions est visible et respecté. Le questionnaire peut s’arrêter plus tôt.',
  },
  {
    icon: Compass,
    title: 'Diversité contrôlée',
    text: 'La sélection évite de répéter le même sujet et couvre plusieurs catégories scientifiques.',
  },
  {
    icon: BookOpen,
    title: 'Traçabilité',
    text: 'Les scores portent la version du modèle. Les données de démonstration restent identifiées.',
  },
]

export function HomePage() {
  const { user } = useAuth()
  const primaryTarget = user
    ? user.onboarding_completed
      ? '/app/recommendations'
      : '/onboarding'
    : '/register'
  const primaryLabel = user ? 'Ouvrir mon espace' : 'Commencer le parcours'

  return (
    <main>
      <section className="border-b border-border/80">
        <div className="mx-auto grid w-full max-w-6xl gap-12 px-5 py-14 sm:px-6 lg:grid-cols-[1.15fr_0.85fr] lg:gap-16 lg:py-24">
          <div className="max-w-2xl">
            <p className="text-sm text-muted-foreground">
              Prototype de recherche · Master IAII
            </p>
            <h1 className="mt-4 text-balance font-serif text-4xl leading-[1.08] sm:text-5xl lg:text-6xl">
              Trouvez les articles qui comptent, sans historique.
            </h1>
            <p className="mt-6 max-w-xl text-lg leading-8 text-muted-foreground">
              Research Discovery apprend vos centres d’intérêt à partir de
              quelques évaluations explicites. Le prototype teste une sélection
              hybride d’articles pour réduire le démarrage à froid.
            </p>

            <div className="mt-8 flex flex-wrap items-center gap-3">
              <Button asChild size="lg">
                <Link to={primaryTarget}>
                  {primaryLabel}
                  <ArrowRight aria-hidden />
                </Link>
              </Button>
              {!user && (
                <Button asChild variant="outline" size="lg">
                  <Link to="/login">J’ai déjà un compte</Link>
                </Button>
              )}
            </div>

            <dl className="mt-10 grid max-w-lg grid-cols-3 gap-4 border-t border-border pt-6 text-sm">
              <div>
                <dt className="text-muted-foreground">Questions</dt>
                <dd className="mt-1 font-serif text-2xl">0 à 20</dd>
              </div>
              <div>
                <dt className="text-muted-foreground">Sélection</dt>
                <dd className="mt-1 font-serif text-2xl">Top 10</dd>
              </div>
              <div>
                <dt className="text-muted-foreground">Avis</dt>
                <dd className="mt-1 font-serif text-2xl">3 types</dd>
              </div>
            </dl>
          </div>

          <aside className="relative lg:pt-10">
            <div className="absolute -left-4 top-0 hidden h-24 w-px bg-border lg:block" />
            <div className="rounded-lg border border-border bg-card p-6 shadow-sm">
              <div className="flex items-center justify-between gap-3">
                <Badge variant="secondary">cs.CL</Badge>
                <span className="text-xs text-muted-foreground">
                  Aperçu du catalogue
                </span>
              </div>
              <h2 className="mt-4 font-serif text-2xl leading-tight">
                Attention Is All You Need
              </h2>
              <p className="mt-1 text-sm text-muted-foreground">
                A. Vaswani et al. · 2017
              </p>
              <p className="mt-4 text-sm leading-6 text-muted-foreground">
                Le Transformer remplace la récurrence par des mécanismes
                d’attention. Un article fondateur pour la suite du catalogue.
              </p>
              <div className="mt-6 flex flex-wrap gap-2">
                <span className="inline-flex items-center rounded-md border border-border px-3 py-1.5 text-xs">
                  Pertinent
                </span>
                <span className="inline-flex items-center rounded-md border border-border px-3 py-1.5 text-xs">
                  Non pertinent
                </span>
                <span className="inline-flex items-center rounded-md px-3 py-1.5 text-xs text-muted-foreground">
                  Passer
                </span>
              </div>
            </div>
            <p className="mt-4 max-w-sm text-xs leading-5 text-muted-foreground">
              Les articles et les scores affichés dans l’application sont des
              données de démonstration. Aucun résultat expérimental n’est
              présenté.
            </p>
          </aside>
        </div>
      </section>

      <section className="mx-auto w-full max-w-6xl px-5 py-16 sm:px-6">
        <div className="max-w-2xl">
          <h2 className="font-serif text-3xl">Trois étapes, un profil qui se précise</h2>
          <p className="mt-3 text-sm leading-6 text-muted-foreground">
            Le parcours reste court. Chaque question consomme le budget, même
            lorsqu’elle est passée.
          </p>
        </div>

        <ol className="mt-10 grid gap-8 md:grid-cols-3">
          {steps.map((step, index) => (
            <li key={step.title} className="border-t border-border pt-5">
              <span className="font-serif text-3xl text-accent">
                0{index + 1}
              </span>
              <h3 className="mt-3 text-xl">{step.title}</h3>
              <p className="mt-2 text-sm leading-6 text-muted-foreground">
                {step.text}
              </p>
            </li>
          ))}
        </ol>
      </section>

      <section className="border-y border-border/80 bg-secondary/40">
        <div className="mx-auto w-full max-w-6xl px-5 py-14 sm:px-6">
          <h2 className="font-serif text-3xl">Ce que le prototype démontre</h2>
          <div className="mt-8 grid gap-8 md:grid-cols-3">
            {principles.map((principle) => {
              const Icon = principle.icon
              return (
                <div key={principle.title} className="border-l border-border pl-5">
                  <Icon className="size-5 text-primary" aria-hidden />
                  <h3 className="mt-3 text-lg">{principle.title}</h3>
                  <p className="mt-2 text-sm leading-6 text-muted-foreground">
                    {principle.text}
                  </p>
                </div>
              )
            })}
          </div>
        </div>
      </section>

      <section className="mx-auto w-full max-w-6xl px-5 py-16 sm:px-6">
        <div className="flex flex-col items-start justify-between gap-6 border-t border-border pt-8 sm:flex-row sm:items-center">
          <div>
            <h2 className="font-serif text-3xl">Prêt à tester le parcours ?</h2>
            <p className="mt-2 text-sm text-muted-foreground">
              Le compte de démonstration accepte n’importe quel email et mot de
              passe.
            </p>
          </div>
          <Button asChild size="lg">
            <Link to={primaryTarget}>
              {primaryLabel}
              <ArrowRight aria-hidden />
            </Link>
          </Button>
        </div>
      </section>
    </main>
  )
}
