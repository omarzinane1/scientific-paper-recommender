import { ArrowRight, Info } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { FavoriteButton } from '@/components/papers/FavoriteButton'
import { FeedbackButtons } from '@/components/papers/FeedbackButtons'
import { formatDate } from '@/lib/utils'
import type {
  Paper,
  RankedPaper,
  RatingValue,
} from '@/services/api/types'

export function PaperCard({
  paper,
  ranked,
  onRate,
  onFavorite,
}: {
  paper: Paper
  ranked?: RankedPaper
  onRate: (value: RatingValue) => Promise<void>
  onFavorite?: (next: boolean) => Promise<void>
}) {
  return (
    <article className="border-b border-border py-7 first:pt-0 last:border-b-0">
      <div className="flex gap-4 sm:gap-6">
        {ranked && (
          <div
            className="hidden w-9 shrink-0 pt-0.5 text-right font-serif text-2xl leading-none text-muted-foreground/70 sm:block"
            aria-label={`Rang ${ranked.rank}`}
          >
            {String(ranked.rank).padStart(2, '0')}
          </div>
        )}

        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-x-3 gap-y-2 text-xs text-muted-foreground">
            <Badge variant="secondary">{paper.categories[0]}</Badge>
            <span>{formatDate(paper.published_at)}</span>
            {ranked && (
              <span className="inline-flex items-center gap-1">
                Indice de classement
                <span className="font-medium text-foreground">
                  {ranked.score.toFixed(2)}
                </span>
              </span>
            )}
          </div>

          <h3 className="mt-2 font-serif text-xl leading-snug sm:text-2xl">
            <Link
              to={`/app/papers/${encodeURIComponent(paper.id)}`}
              className="rounded-sm hover:text-primary hover:underline hover:underline-offset-4"
            >
              {paper.title}
            </Link>
          </h3>

          <p className="mt-1 text-sm text-muted-foreground">
            {paper.authors.join(', ')}
          </p>

          <p className="mt-3 line-clamp-3 text-sm leading-6 text-muted-foreground">
            {paper.abstract}
          </p>

          {ranked?.explanation && (
            <p className="mt-2 flex items-start gap-1.5 text-xs leading-5 text-muted-foreground">
              <Info className="mt-0.5 size-3.5 shrink-0 text-primary" aria-hidden />
              <span>
                <span className="font-medium text-foreground">Pourquoi ?</span>{' '}
                {ranked.explanation}
              </span>
            </p>
          )}

          <div className="mt-4 flex flex-wrap items-center gap-2">
            <FeedbackButtons value={paper.my_rating} onRate={onRate} />
            {onFavorite && (
              <FavoriteButton
                isFavorite={paper.is_favorite}
                onToggle={onFavorite}
              />
            )}
            <Button asChild variant="ghost" size="sm">
              <Link to={`/app/papers/${encodeURIComponent(paper.id)}`}>
                Voir le détail
                <ArrowRight aria-hidden />
              </Link>
            </Button>
          </div>
        </div>
      </div>
    </article>
  )
}
