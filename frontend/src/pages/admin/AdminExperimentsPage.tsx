import { useCallback } from 'react'
import { FlaskConical, RefreshCw, ShieldCheck } from 'lucide-react'
import { EmptyState } from '@/components/common/EmptyState'
import { ErrorState } from '@/components/common/ErrorState'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { useAsync } from '@/hooks/useAsync'
import { api } from '@/services/api'

function toMessage(error: unknown) {
  return error instanceof Error ? error.message : 'Une erreur est survenue.'
}

function formatTimestamp(value: string) {
  return new Intl.DateTimeFormat('fr-FR', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(value))
}

export function AdminExperimentsPage() {
  const load = useCallback(() => api.admin.experiments(), [])
  const { data, loading, error, refetch } = useAsync(load, 'admin-experiments')

  return (
    <div>
      <header className="flex flex-wrap items-start justify-between gap-4 border-b border-border pb-6">
        <div className="max-w-2xl">
          <p className="flex items-center gap-1.5 text-sm text-muted-foreground">
            <ShieldCheck className="size-4" aria-hidden />
            Administration
          </p>
          <h1 className="mt-1 font-serif text-3xl sm:text-4xl">
            Résultats expérimentaux
          </h1>
          <p className="mt-3 text-sm leading-6 text-muted-foreground">
            Vue agrégée des runs hors ligne, par méthode et par budget. Accès
            réservé au rôle administrateur.
          </p>
        </div>
        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={refetch}
          disabled={loading}
        >
          <RefreshCw className={loading ? 'animate-spin' : undefined} aria-hidden />
          Actualiser
        </Button>
      </header>

      <p className="mt-4 rounded-md border border-border bg-secondary/50 px-3 py-2 text-xs leading-5 text-muted-foreground">
        Aucun chiffre fictif n’est affiché. Cette page ne montre que les runs
        réellement exposés par le backend via <code>GET /admin/experiments</code>.
      </p>

      <div className="mt-6">
        {loading && (
          <div className="space-y-3" aria-busy="true" aria-live="polite">
            <span className="sr-only">Chargement des expériences…</span>
            <Skeleton className="h-8 w-56" />
            <Skeleton className="h-24 w-full rounded-lg" />
            <Skeleton className="h-24 w-full rounded-lg" />
          </div>
        )}

        {!loading && error && (
          <ErrorState
            title="Les résultats n’ont pas pu être chargés."
            description={toMessage(error)}
            onRetry={refetch}
          />
        )}

        {!loading && !error && data && data.items.length === 0 && (
          <>
            <EmptyState
              icon={<FlaskConical className="size-6" />}
              title="Aucun run expérimental publié"
              description="Le backend n’a pas encore exposé de résultats. Le prototype frontend ne fabrique ni courbe ni métrique : la page restera vide tant que des runs réels ne seront pas disponibles."
            />
            <section className="mt-5 rounded-lg border border-border bg-card p-5 sm:p-6">
              <h2 className="font-serif text-xl">Contenu prévu</h2>
              <ul className="mt-3 space-y-2 text-sm leading-6 text-muted-foreground">
                <li>Méthode évaluée et budget de questions associé.</li>
                <li>Métriques hors ligne importées depuis les artefacts validés.</li>
                <li>Version du modèle et date du run.</li>
                <li>Comparaison des méthodes à budget identique.</li>
              </ul>
              <p className="mt-3 text-xs leading-5 text-muted-foreground">
                Les résultats seront branchés sur <code>experiments/results</code>{' '}
                lorsque le pipeline d’évaluation sera disponible.
              </p>
            </section>
          </>
        )}

        {!loading && !error && data && data.items.length > 0 && (
          <div className="overflow-x-auto rounded-lg border border-border bg-card">
            <table className="w-full text-left text-sm">
              <caption className="sr-only">
                Runs expérimentaux par méthode et budget
              </caption>
              <thead className="border-b border-border bg-secondary/50 text-xs text-muted-foreground">
                <tr>
                  <th scope="col" className="px-4 py-3 font-medium">
                    Méthode
                  </th>
                  <th scope="col" className="px-4 py-3 font-medium">
                    Budget
                  </th>
                  <th scope="col" className="px-4 py-3 font-medium">
                    Métriques
                  </th>
                  <th scope="col" className="px-4 py-3 font-medium">
                    Modèle
                  </th>
                  <th scope="col" className="px-4 py-3 font-medium">
                    Date
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {data.items.map((run) => (
                  <tr key={run.id}>
                    <td className="px-4 py-3 font-medium">{run.method}</td>
                    <td className="px-4 py-3">{run.budget}</td>
                    <td className="px-4 py-3">
                      <div className="flex flex-wrap gap-1.5">
                        {Object.entries(run.metrics).map(([metric, value]) => (
                          <Badge key={metric} variant="outline">
                            {metric} : {value}
                          </Badge>
                        ))}
                      </div>
                    </td>
                    <td className="px-4 py-3 text-muted-foreground">
                      {run.model_version}
                    </td>
                    <td className="px-4 py-3 text-muted-foreground">
                      {formatTimestamp(run.created_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
