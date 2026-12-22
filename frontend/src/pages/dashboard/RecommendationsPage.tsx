import { useCallback, useState } from 'react'
import { ClipboardList, Info, SlidersHorizontal } from 'lucide-react'
import { Link } from 'react-router-dom'
import { EmptyState } from '@/components/common/EmptyState'
import { ErrorState } from '@/components/common/ErrorState'
import { PaperCard } from '@/components/papers/PaperCard'
import { PaperSkeleton } from '@/components/papers/PaperSkeleton'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { useAsync } from '@/hooks/useAsync'
import { api, isMockMode } from '@/services/api'
import type { RatingValue } from '@/services/api/types'

function toMessage(error: unknown) {
  return error instanceof Error ? error.message : 'Une erreur est survenue.'
}

export function RecommendationsPage() {
  const load = useCallback(() => api.recommendations.list(), [])
  const { data, loading, error, refetch } = useAsync(load, 'recommendations')
  const [overrides, setOverrides] = useState<Record<string, RatingValue>>({})
  const [favoriteOverrides, setFavoriteOverrides] = useState<
    Record<string, boolean>
  >({})
  const [actionError, setActionError] = useState<string | null>(null)

  const items = (data?.items ?? []).map((item) => {
    const rating = overrides[item.paper.id]
    const favorite = favoriteOverrides[item.paper.id]
    return {
      ...item,
      paper: {
        ...item.paper,
        my_rating: rating ?? item.paper.my_rating,
        is_favorite: favorite ?? item.paper.is_favorite,
      },
    }
  })

  async function handleRate(paperId: string, value: RatingValue) {
    setActionError(null)
    try {
      const result = await api.papers.rate(paperId, value)
      const nextValue = result.value
      if (nextValue) {
        setOverrides((current) => ({ ...current, [paperId]: nextValue }))
      } else {
        setOverrides((current) => {
          const next = { ...current }
          delete next[paperId]
          return next
        })
      }
      // Le profil change : on recharge pour réordonner et exclure l’article.
      refetch()
    } catch (rateError) {
      setActionError(toMessage(rateError))
    }
  }

  async function handleFavorite(paperId: string, next: boolean) {
    setActionError(null)
    try {
      const result = next
        ? await api.favorites.add(paperId)
        : await api.favorites.remove(paperId)
      setFavoriteOverrides((current) => ({
        ...current,
        [paperId]: result.is_favorite,
      }))
    } catch (favoriteError) {
      setActionError(toMessage(favoriteError))
    }
  }

  return (
    <div>
      <header className="flex flex-wrap items-start justify-between gap-4 border-b border-border pb-6">
        <div className="max-w-2xl">
          <p className="text-sm text-muted-foreground">Sélection personnalisée</p>
          <h1 className="mt-1 font-serif text-3xl sm:text-4xl">Pour vous</h1>
          <p className="mt-3 text-sm leading-6 text-muted-foreground">
            {items.length > 0
              ? `${items.length} article(s) classés à partir de votre profil.`
              : 'Votre sélection apparaîtra ici après le questionnaire.'}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button asChild variant="outline" size="sm">
            <Link to="/onboarding">
              <SlidersHorizontal aria-hidden />
              Ajuster mes préférences
            </Link>
          </Button>
        </div>
      </header>

      <p className="mt-4 flex items-start gap-2 rounded-md border border-border bg-secondary/50 px-3 py-2 text-xs leading-5 text-muted-foreground">
        <Info className="mt-0.5 size-4 shrink-0 text-primary" aria-hidden />
        <span>
          {isMockMode
            ? "L’indice de classement est un score de démonstration (mock-v1). Il ordonne les articles ; ce n’est ni une probabilité ni un résultat expérimental."
            : "Le score estime la pertinence de chaque article selon votre profil. Il sert au classement et ne constitue ni une probabilité calibrée ni un résultat expérimental."}
        </span>
      </p>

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
            <span className="sr-only">Chargement des recommandations…</span>
            {Array.from({ length: 3 }).map((_, index) => (
              <PaperSkeleton key={index} />
            ))}
          </div>
        )}

        {!loading && error && (
          <ErrorState
            title="La sélection n’a pas pu être chargée."
            description={toMessage(error)}
            onRetry={refetch}
          />
        )}

        {!loading && !error && data && items.length === 0 && (
          <EmptyState
            icon={<ClipboardList className="size-6" />}
            title="Aucune recommandation pour le moment"
            description="Répondez à quelques questions pour que la sélection s’appuie sur vos préférences. Les réponses passées n’enregistrent aucune préférence négative."
            action={
              <Button asChild>
                <Link to="/onboarding">Commencer le questionnaire</Link>
              </Button>
            }
          />
        )}

        {!loading && !error && items.length > 0 && (
          <>
            <div className="mb-4 flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
              <Badge variant="outline">{data?.limit ?? items.length} maximum</Badge>
              <Badge variant="outline">{items[0].model_version}</Badge>
              <span>
                {data?.total ?? items.length} article(s) candidat(s) dans le
                {" "}{isMockMode ? "catalogue de démonstration" : "catalogue scientifique"}
              </span>
            </div>
            <div className="rounded-lg border border-border bg-card px-5 py-2 sm:px-7">
              {items.map((item) => (
                <PaperCard
                  key={item.paper.id}
                  paper={item.paper}
                  ranked={item}
                  onRate={(value) => handleRate(item.paper.id, value)}
                  onFavorite={(next) => handleFavorite(item.paper.id, next)}
                />
              ))}
            </div>
          </>
        )}
      </div>
    </div>
  )
}
