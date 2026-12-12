import { useCallback, useState } from 'react'
import { Heart, Library } from 'lucide-react'
import { Link } from 'react-router-dom'
import { EmptyState } from '@/components/common/EmptyState'
import { ErrorState } from '@/components/common/ErrorState'
import { PaperCard } from '@/components/papers/PaperCard'
import { PaperSkeleton } from '@/components/papers/PaperSkeleton'
import { Button } from '@/components/ui/button'
import { useAsync } from '@/hooks/useAsync'
import { api } from '@/services/api'
import type { RatingValue } from '@/services/api/types'

function toMessage(error: unknown) {
  return error instanceof Error ? error.message : 'Une erreur est survenue.'
}

export function FavoritesPage() {
  const load = useCallback(() => api.favorites.list(), [])
  const { data, loading, error, refetch } = useAsync(load, 'favorites')
  const [removedIds, setRemovedIds] = useState<Set<string>>(new Set())
  const [ratingOverrides, setRatingOverrides] = useState<
    Record<string, RatingValue>
  >({})
  const [actionError, setActionError] = useState<string | null>(null)

  const items = (data?.items ?? [])
    .filter((paper) => !removedIds.has(paper.id))
    .map((paper) => ({
      ...paper,
      my_rating: ratingOverrides[paper.id] ?? paper.my_rating,
    }))

  async function handleRate(paperId: string, value: RatingValue) {
    setActionError(null)
    try {
      const result = await api.papers.rate(paperId, value)
      const nextValue = result.value
      setRatingOverrides((current) => {
        const next = { ...current }
        if (nextValue) next[paperId] = nextValue
        else delete next[paperId]
        return next
      })
    } catch (rateError) {
      setActionError(toMessage(rateError))
    }
  }

  async function handleFavorite(paperId: string) {
    setActionError(null)
    try {
      await api.favorites.remove(paperId)
      setRemovedIds((current) => {
        const next = new Set(current)
        next.add(paperId)
        return next
      })
    } catch (favoriteError) {
      setActionError(toMessage(favoriteError))
    }
  }

  return (
    <div>
      <header className="flex flex-wrap items-start justify-between gap-4 border-b border-border pb-6">
        <div className="max-w-2xl">
          <p className="text-sm text-muted-foreground">Bibliothèque</p>
          <h1 className="mt-1 font-serif text-3xl sm:text-4xl">Mes favoris</h1>
          <p className="mt-3 text-sm leading-6 text-muted-foreground">
            Retrouvez les articles sauvegardés. Retirer un favori ne supprime
            pas votre évaluation.
          </p>
        </div>
        <Button asChild variant="outline" size="sm">
          <Link to="/app/papers">
            <Library aria-hidden />
            Explorer le catalogue
          </Link>
        </Button>
      </header>

      {actionError && (
        <p
          className="mt-4 rounded-md border border-destructive/30 bg-destructive/5 px-3 py-2 text-sm text-destructive"
          role="alert"
        >
          {actionError}
        </p>
      )}

      <div className="mt-6">
        {loading && (
          <div aria-busy="true" aria-live="polite">
            <span className="sr-only">Chargement des favoris…</span>
            {Array.from({ length: 3 }).map((_, index) => (
              <PaperSkeleton key={index} />
            ))}
          </div>
        )}

        {!loading && error && (
          <ErrorState
            title="Les favoris n’ont pas pu être chargés."
            description={toMessage(error)}
            onRetry={refetch}
          />
        )}

        {!loading && !error && data && items.length === 0 && (
          <EmptyState
            icon={<Heart className="size-6" />}
            title="Aucun favori pour le moment"
            description="Ajoutez un article depuis le catalogue ou votre sélection pour le retrouver ici."
            action={
              <Button asChild>
                <Link to="/app/papers">Parcourir le catalogue</Link>
              </Button>
            }
          />
        )}

        {!loading && !error && items.length > 0 && (
          <>
            <p className="mb-4 text-xs text-muted-foreground">
              {items.length} article(s) sauvegardé(s)
            </p>
            <div className="rounded-lg border border-border bg-card px-5 py-2 sm:px-7">
              {items.map((paper) => (
                <PaperCard
                  key={paper.id}
                  paper={paper}
                  onRate={(value) => handleRate(paper.id, value)}
                  onFavorite={() => handleFavorite(paper.id)}
                />
              ))}
            </div>
          </>
        )}
      </div>
    </div>
  )
}
