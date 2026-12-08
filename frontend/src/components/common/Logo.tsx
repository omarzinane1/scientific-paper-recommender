import { BookOpen } from 'lucide-react'
import { Link } from 'react-router-dom'
import { cn } from '@/lib/utils'

export function Logo({
  className,
  compact = false,
}: {
  className?: string
  compact?: boolean
}) {
  return (
    <Link
      to="/"
      className={cn(
        'inline-flex items-center gap-2.5 rounded-sm text-foreground',
        className,
      )}
      aria-label="Research Discovery, accueil"
    >
      <span className="flex size-9 shrink-0 items-center justify-center rounded-md border border-primary/20 bg-primary text-primary-foreground">
        <BookOpen className="size-4" aria-hidden />
      </span>
      {!compact && (
        <span className="font-serif text-lg leading-tight">
          Research <span className="text-primary">Discovery</span>
        </span>
      )}
    </Link>
  )
}
