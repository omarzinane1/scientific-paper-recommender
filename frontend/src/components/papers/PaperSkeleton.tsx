import { Skeleton } from '@/components/ui/skeleton'

export function PaperSkeleton() {
  return (
    <div className="border-b border-border py-7 first:pt-0">
      <div className="flex gap-6">
        <Skeleton className="hidden h-8 w-9 sm:block" />
        <div className="flex-1 space-y-3">
          <div className="flex gap-2">
            <Skeleton className="h-5 w-16 rounded-full" />
            <Skeleton className="h-5 w-24" />
          </div>
          <Skeleton className="h-7 w-4/5" />
          <Skeleton className="h-4 w-1/2" />
          <Skeleton className="h-4 w-full" />
          <Skeleton className="h-4 w-11/12" />
          <div className="flex gap-2 pt-2">
            <Skeleton className="h-8 w-24" />
            <Skeleton className="h-8 w-28" />
          </div>
        </div>
      </div>
    </div>
  )
}
