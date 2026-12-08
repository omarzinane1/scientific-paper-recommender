import { Inbox } from 'lucide-react'
import type { ReactNode } from 'react'

export function EmptyState({
  title,
  description,
  action,
  icon,
}: {
  title: string
  description: string
  action?: ReactNode
  icon?: ReactNode
}) {
  return (
    <div className="flex flex-col items-start gap-3 rounded-lg border border-border bg-card p-8">
      <span className="text-muted-foreground" aria-hidden>
        {icon ?? <Inbox className="size-6" />}
      </span>
      <h2 className="font-serif text-xl">{title}</h2>
      <p className="max-w-xl text-sm leading-6 text-muted-foreground">
        {description}
      </p>
      {action}
    </div>
  )
}
