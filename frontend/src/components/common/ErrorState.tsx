import { AlertCircle } from 'lucide-react'
import { Button } from '@/components/ui/button'

export function ErrorState({
  title = 'Impossible de charger cette page.',
  description = 'Vérifiez votre connexion puis réessayez.',
  onRetry,
}: {
  title?: string
  description?: string
  onRetry?: () => void
}) {
  return (
    <div
      className="flex flex-col items-start gap-3 rounded-lg border border-destructive/30 bg-card p-6"
      role="alert"
    >
      <div className="flex items-center gap-2 text-destructive">
        <AlertCircle className="size-5" aria-hidden />
        <h2 className="font-serif text-lg text-foreground">{title}</h2>
      </div>
      <p className="text-sm leading-6 text-muted-foreground">{description}</p>
      {onRetry && (
        <Button variant="outline" size="sm" onClick={onRetry}>
          Réessayer
        </Button>
      )}
    </div>
  )
}
