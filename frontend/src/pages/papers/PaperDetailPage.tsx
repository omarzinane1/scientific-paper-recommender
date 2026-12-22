import { useCallback, useState } from 'react'
import { ArrowLeft, ExternalLink, Info } from 'lucide-react'
import { Link, useParams } from 'react-router-dom'
import { ErrorState } from '@/components/common/ErrorState'
import { FavoriteButton } from '@/components/papers/FavoriteButton'
import { FeedbackButtons } from '@/components/papers/FeedbackButtons'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Separator } from '@/components/ui/separator'
import { Skeleton } from '@/components/ui/skeleton'
import { useAsync } from '@/hooks/useAsync'
import { api, ApiError, isMockMode } from '@/services/api'
import type { RatingValue } from '@/services/api/types'
import { formatDate } from '@/lib/utils'

function toMessage(error: unknown) {
  return error instanceof Error ? error.message : 'Une erreur est survenue.'
}

export function PaperDetailPage() {
  const { id = '' } = useParams()
  const load = useCallback(() => api.papers.get(id), [id])
  const { data: paper, loading, error, refetch } = useAsync(load, `paper:${id}`)
  const [rating, setRating] = useState<RatingValue | null>(null)
  const [favorite, setFavorite] = useState<boolean | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)

  const currentRating = rating ?? paper?.my_rating ?? null
  const currentFavorite = favorite ?? paper?.is_favorite ?? false

  async function handleRate(value: RatingValue) {
    setActionError(null)
    try {
      const result = await api.papers.rate(id, value)
      setRating(result.value)
    } catch (rateError) {
      setActionError(toMessage(rateError))
    }
  }

  async function handleFavorite(next: boolean) {
    setActionError(null)
    try {
      const result = next
        ? await api.favorites.add(id)
        : await api.favorites.remove(id)
      setFavorite(result.is_favorite)
    } catch (favoriteError) {
      setActionError(toMessage(favoriteError))
    }
  }

  const notFound = error instanceof ApiError && error.code === 'NOT_FOUND'

  return (
    <div className="mx-auto max-w-3xl">
      <Button asChild variant="ghost" size="sm" className="-ml-2">
        <Link to="/app/recommendations">
          <ArrowLeft aria-hidden />
          Retour à la sélection
        </Link>
      </Button>

      {loading && (
        <div className="mt-6 space-y-4" aria-busy="true" aria-live="polite">
          <span className="sr-only">Chargement de l’article…</span>
          <Skeleton className="h-5 w-24 rounded-full" />
          <Skeleton className="h-10 w-11/12" />
          <Skeleton className="h-4 w-1/2" />
          <Skeleton className="h-4 w-full" />
          <Skeleton className="h-4 w-full" />
          <Skeleton className="h-4 w-4/5" />
        </div>
      )}

      {!loading && error && (
        <div className="mt-6">
          <ErrorState
            title={
              notFound ? 'Cet article est introuvable.' : 'Article indisponible.'
            }
            description={
              notFound
                ? 'Il n’existe pas dans le catalogue.'
                : toMessage(error)
            }
            onRetry={notFound ? undefined : refetch}
          />
        </div>
      )}

      {!loading && paper && (
        <article className="mt-6">
          <div className="flex flex-wrap items-center gap-x-3 gap-y-2 text-xs text-muted-foreground">
            {paper.categories.map((category) => (
              <Badge key={category} variant="secondary">
                {category}
              </Badge>
            ))}
            <span>{formatDate(paper.published_at)}</span>
            <span className="rounded-full border border-border px-2 py-0.5">
              {isMockMode ? "mock-v1" : "arXiv"}
            </span>
          </div>

          <h1 className="mt-4 text-balance font-serif text-3xl leading-tight sm:text-4xl">
            {paper.title}
          </h1>
          <p className="mt-3 text-sm leading-6 text-muted-foreground">
            {paper.authors.join(', ')}
          </p>

          <div className="mt-5 flex flex-wrap items-center gap-2">
            <Button asChild variant="outline" size="sm">
              <a href={paper.source_url} target="_blank" rel="noreferrer">
                Consulter la source
                <ExternalLink aria-hidden />
              </a>
            </Button>
            <FavoriteButton
              isFavorite={currentFavorite}
              onToggle={handleFavorite}
            />
          </div>

          <Separator className="my-7" />

          <section aria-labelledby="abstract-title">
            <h2 id="abstract-title" className="font-serif text-xl">
              Résumé
            </h2>
            <p className="mt-3 text-sm leading-7 text-muted-foreground">
              {paper.abstract}
            </p>
            <p className="mt-3 text-xs leading-5 text-muted-foreground">
              {isMockMode ? "Résumé de démonstration, reformulé pour le prototype." : "Résumé issu des métadonnées arXiv."} Le texte officiel reste disponible via la source.
            </p>
          </section>

          <Separator className="my-7" />

          <section aria-labelledby="feedback-title">
            <h2 id="feedback-title" className="font-serif text-xl">
              Votre avis
            </h2>
            <p className="mt-2 text-sm text-muted-foreground">
              Votre évaluation ajuste le profil et la sélection.
            </p>
            <div className="mt-4">
              <FeedbackButtons value={currentRating} onRate={handleRate} />
            </div>
            {actionError && (
              <p
                className="mt-3 rounded-md border border-destructive/30 bg-destructive/5 px-3 py-2 text-sm text-destructive"
                role="alert"
              >
                {actionError}
              </p>
            )}
          </section>

          <p className="mt-8 flex items-start gap-2 rounded-md border border-border bg-secondary/50 px-3 py-2 text-xs leading-5 text-muted-foreground">
            <Info className="mt-0.5 size-4 shrink-0 text-primary" aria-hidden />
            <span>
              {isMockMode ? "Article issu du catalogue de démonstration." : "Article issu du catalogue scientifique arXiv."} Aucun score de pertinence en pourcentage n’est affiché.
            </span>
          </p>
        </article>
      )}
    </div>
  )
}
