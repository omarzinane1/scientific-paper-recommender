import { useState } from 'react'
import { Heart } from 'lucide-react'
import { Button } from '@/components/ui/button'

export function FavoriteButton({
  isFavorite,
  onToggle,
  disabled = false,
  size = 'sm',
}: {
  isFavorite: boolean
  onToggle: (next: boolean) => Promise<void>
  disabled?: boolean
  size?: 'sm' | 'default'
}) {
  const [pending, setPending] = useState(false)

  async function handleToggle() {
    setPending(true)
    try {
      await onToggle(!isFavorite)
    } finally {
      setPending(false)
    }
  }

  return (
    <Button
      type="button"
      variant={isFavorite ? 'secondary' : 'outline'}
      size={size}
      onClick={() => void handleToggle()}
      disabled={disabled || pending}
      aria-pressed={isFavorite}
      aria-label={
        isFavorite ? 'Retirer des favoris' : 'Ajouter aux favoris'
      }
    >
      <Heart
        className={isFavorite ? 'fill-current text-primary' : undefined}
        aria-hidden
      />
      {pending ? 'Mise à jour…' : isFavorite ? 'Retirer' : 'Favori'}
    </Button>
  )
}
