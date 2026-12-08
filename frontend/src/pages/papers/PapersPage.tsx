import { useCallback, useState } from 'react'
import type { FormEvent } from 'react'
import { Search, SearchX } from 'lucide-react'
import { useSearchParams } from 'react-router-dom'
import { EmptyState } from '@/components/common/EmptyState'
import { ErrorState } from '@/components/common/ErrorState'
import { Pagination } from '@/components/common/Pagination'
import { PaperCard } from '@/components/papers/PaperCard'
import { PaperSkeleton } from '@/components/papers/PaperSkeleton'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { useAsync } from '@/hooks/useAsync'
import { api } from '@/services/api'
import type { PaperSort, RatingValue } from '@/services/api/types'

const PAGE_SIZE = 20

const SORT_OPTIONS: { value: PaperSort; label: string }[] = [
  { value: 'relevance', label: 'Pertinence' },
  { value: 'recent', label: 'Plus récents' },
  { value: 'title', label: 'Titre A–Z' },
]

function toMessage(error: unknown) {
  return error instanceof Error ? error.message : 'Une erreur est survenue.'
}

export function PapersPage() {
  const [params, setParams] = useSearchParams()
  const q = (params.get('q') ?? '').trim()
  const category = params.get('category') ?? ''
  const sortParam = params.get('sort')
  const sort: PaperSort =
    sortParam === 'recent' || sortParam === 'title' ? sortParam : 'relevance'
  const page = Math.max(1, Number(params.get('page') ?? '1') || 1)

  const load = useCallback(
    () =>
      api.papers.list({
        q,
        category: category || undefined,
        page,
        limit: PAGE_SIZE,
        sort,
      }),
    [q, category, page, sort],
  )
  const { data, loading, error, refetch } = useAsync(
    load,
    `papers:${q}:${category}:${page}:${sort}`,
  )

  const loadCategories = useCallback(() => api.papers.categories(), [])
  const { data: categories } = useAsync(loadCategories, 'paper-categories')

  const [ratingOverrides, setRatingOverrides] = useState<
    Record<string, RatingValue>
  >({})
  const [favoriteOverrides, setFavoriteOverrides] = useState<
    Record<string, boolean>
  >({})
  const [actionError, setActionError] = useState<string | null>(null)

  const items = (data?.items ?? []).map((paper) => ({
    ...paper,
    my_rating: ratingOverrides[paper.id] ?? paper.my_rating,
    is_favorite: favoriteOverrides[paper.id] ?? paper.is_favorite,
  }))

  function updateParams(
    patch: Record<string, string | null>,
    resetPage = true,
  ) {
    const next = new URLSearchParams(params)
    for (const [key, value] of Object.entries(patch)) {
      if (value) next.set(key, value)
      else next.delete(key)
    }
    if (resetPage) next.delete('page')
    setParams(next)
  }

  function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const value = String(new FormData(event.currentTarget).get('q') ?? '').trim()
    updateParams({ q: value || null })
  }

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

  const hasFilters = Boolean(q || category)

  return (
    <div>
      <header className="border-b border-border pb-6">
        <p className="text-sm text-muted-foreground">Catalogue / recherche</p>
        <h1 className="mt-1 font-serif text-3xl sm:text-4xl">
          Explorer les articles
        </h1>
        <p className="mt-3 max-w-2xl text-sm leading-6 text-muted-foreground">
          Recherchez par titre, auteur, mot-clé ou catégorie. Les articles
          proviennent du catalogue de démonstration.
        </p>

        <form
          className="mt-6 flex flex-col gap-2 sm:flex-row"
          role="search"
          onSubmit={handleSearch}
        >
          <div className="relative flex-1">
            <Search
              className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground"
              aria-hidden
            />
            <Input
              key={q}
              name="q"
              defaultValue={q}
              placeholder="Titre, auteur, mot-clé…"
              aria-label="Rechercher dans le catalogue"
              className="pl-9"
            />
          </div>
          <Button type="submit">Rechercher</Button>
          {hasFilters && (
            <Button
              type="button"
              variant="ghost"
              onClick={() => setParams(new URLSearchParams())}
            >
              Réinitialiser
            </Button>
          )}
        </form>
      </header>

      <div className="mt-5 flex flex-wrap items-end gap-4">
        <div className="space-y-1.5">
          <Label htmlFor="category-filter" className="text-xs">
            Catégorie
          </Label>
          <select
            id="category-filter"
            value={category}
            onChange={(event) =>
              updateParams({ category: event.target.value || null })
            }
            className="h-10 min-w-40 rounded-md border border-input bg-card px-3 text-sm text-foreground"
          >
            <option value="">Toutes</option>
            {(categories ?? []).map((option) => (
              <option key={option} value={option}>
                {option}
              </option>
            ))}
          </select>
        </div>

        <div className="space-y-1.5">
          <Label htmlFor="sort-filter" className="text-xs">
            Trier
          </Label>
          <select
            id="sort-filter"
            value={sort}
            onChange={(event) =>
              updateParams({
                sort: event.target.value === 'relevance' ? null : event.target.value,
              })
            }
            className="h-10 min-w-40 rounded-md border border-input bg-card px-3 text-sm text-foreground"
          >
            {SORT_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </div>

        <p className="ml-auto text-sm text-muted-foreground">
          {data ? `${data.total} article(s)` : 'Recherche…'}
        </p>
      </div>

      {actionError && (
        <p
          className="mt-4 rounded-md border border-destructive/30 bg-destructive/5 px-3 py-2 text-sm text-destructive"
          role="alert"
        >
          {actionError}
        </p>
      )}

      <div className="mt-5">
        {loading && (
          <div aria-busy="true" aria-live="polite">
            <span className="sr-only">Chargement du catalogue…</span>
            {Array.from({ length: 4 }).map((_, index) => (
              <PaperSkeleton key={index} />
            ))}
          </div>
        )}

        {!loading && error && (
          <ErrorState
            title="Le catalogue n’a pas pu être chargé."
            description={toMessage(error)}
            onRetry={refetch}
          />
        )}

        {!loading && !error && data && items.length === 0 && (
          <EmptyState
            icon={<SearchX className="size-6" />}
            title="Aucun article ne correspond"
            description="Essayez un autre mot-clé, une autre catégorie, ou réinitialisez les filtres."
            action={
              <Button
                type="button"
                variant="outline"
                onClick={() => setParams(new URLSearchParams())}
              >
                Réinitialiser les filtres
              </Button>
            }
          />
        )}

        {!loading && !error && items.length > 0 && (
          <>
            <div className="rounded-lg border border-border bg-card px-5 py-2 sm:px-7">
              {items.map((paper) => (
                <PaperCard
                  key={paper.id}
                  paper={paper}
                  onRate={(value) => handleRate(paper.id, value)}
                  onFavorite={(next) => handleFavorite(paper.id, next)}
                />
              ))}
            </div>
            <Pagination
              page={data?.page ?? page}
              limit={data?.limit ?? PAGE_SIZE}
              total={data?.total ?? 0}
              onPageChange={(next) =>
                updateParams({ page: String(next) }, false)
              }
            />
          </>
        )}
      </div>
    </div>
  )
}
