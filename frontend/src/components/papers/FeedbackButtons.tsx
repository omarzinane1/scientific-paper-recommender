import { useState } from 'react'
import { Check, SkipForward, ThumbsDown, ThumbsUp } from 'lucide-react'
import { Button } from '@/components/ui/button'
import type { AnswerValue, RatingValue } from '@/services/api/types'

export function FeedbackButtons({
  value = null,
  onRate,
  onSkip,
  disabled = false,
  size = 'sm',
}: {
  value?: RatingValue | null
  onRate: (value: RatingValue) => Promise<void>
  onSkip?: () => Promise<void>
  disabled?: boolean
  size?: 'sm' | 'default'
}) {
  const [pending, setPending] = useState<AnswerValue | null>(null)
  const busy = pending !== null || disabled

  async function handle(answer: AnswerValue) {
    setPending(answer)
    try {
      if (answer === 'skip') {
        if (onSkip) await onSkip()
      } else {
        await onRate(answer)
      }
    } finally {
      setPending(null)
    }
  }

  return (
    <div className="flex flex-wrap items-center gap-2">
      <Button
        type="button"
        size={size}
        variant={value === 'like' ? 'default' : 'outline'}
        onClick={() => void handle('like')}
        disabled={busy}
        aria-pressed={value === 'like'}
      >
        <ThumbsUp aria-hidden />
        {pending === 'like' ? 'Enregistrement…' : 'Pertinent'}
      </Button>
      <Button
        type="button"
        size={size}
        variant={value === 'dislike' ? 'destructive' : 'outline'}
        onClick={() => void handle('dislike')}
        disabled={busy}
        aria-pressed={value === 'dislike'}
      >
        <ThumbsDown aria-hidden />
        {pending === 'dislike' ? 'Enregistrement…' : 'Non pertinent'}
      </Button>
      {onSkip && (
        <Button
          type="button"
          size={size}
          variant="ghost"
          onClick={() => void handle('skip')}
          disabled={busy}
        >
          <SkipForward aria-hidden />
          {pending === 'skip' ? 'Passage…' : 'Passer'}
        </Button>
      )}
      {value && pending === null && (
        <span className="inline-flex items-center gap-1 text-xs text-muted-foreground">
          <Check className="size-3.5 text-accent" aria-hidden />
          Avis enregistré
        </span>
      )}
    </div>
  )
}
