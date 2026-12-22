import { useEffect, useState } from 'react'
import type { FormEvent, ReactNode } from 'react'
import {
  ClipboardList,
  FlaskConical,
  Heart,
  Library,
  LogOut,
  Menu,
  RotateCcw,
  Search,
  Sparkles,
  UserRound,
  X,
} from 'lucide-react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { Logo } from '@/components/common/Logo'
import { SkipLink } from '@/components/common/SkipLink'
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from '@/components/ui/alert-dialog'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Separator } from '@/components/ui/separator'
import { useAuth } from '@/features/auth/auth-context'
import { api, isMockMode } from '@/services/api'
import { cn, initials } from '@/lib/utils'

function NavItem({
  to,
  icon,
  label,
  badge,
  disabled = false,
  onNavigate,
}: {
  to: string
  icon: ReactNode
  label: string
  badge?: string
  disabled?: boolean
  onNavigate?: () => void
}) {
  if (disabled) {
    return (
      <span
        aria-disabled="true"
        className="flex items-center gap-3 rounded-md px-3 py-2 text-sm text-muted-foreground/60"
      >
        <span className="text-muted-foreground/60">{icon}</span>
        <span className="flex-1">{label}</span>
        {badge && (
          <Badge variant="outline" className="text-[10px]">
            {badge}
          </Badge>
        )}
      </span>
    )
  }

  return (
    <NavLink
      to={to}
      onClick={onNavigate}
      className={({ isActive }) =>
        cn(
          'flex items-center gap-3 rounded-md px-3 py-2 text-sm transition-colors',
          isActive
            ? 'bg-sidebar-accent font-medium text-sidebar-accent-foreground'
            : 'text-sidebar-foreground/80 hover:bg-sidebar-accent/60 hover:text-sidebar-accent-foreground',
        )
      }
    >
      <span>{icon}</span>
      <span className="flex-1">{label}</span>
      {badge && (
        <Badge variant="outline" className="text-[10px]">
          {badge}
        </Badge>
      )}
    </NavLink>
  )
}

function SidebarContent({ onNavigate }: { onNavigate?: () => void }) {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  async function handleLogout() {
    await logout()
    onNavigate?.()
    navigate('/')
  }

  async function resetDemo() {
    try {
      await api.auth.logout()
    } catch {
      // The local reset still runs when the backend session is already gone.
    }
    api.reset()
    window.location.assign('/')
  }

  return (
    <div className="flex h-full flex-col">
      <div className="px-5 py-5">
        <Logo />
      </div>
      <Separator />
      <nav
        className="flex-1 space-y-1 overflow-y-auto px-3 py-4"
        aria-label="Navigation de l’espace personnel"
      >
        <p className="px-3 pb-2 text-xs font-medium text-muted-foreground">
          Espace personnel
        </p>
        <NavItem
          to="/app/recommendations"
          icon={<Sparkles className="size-4" aria-hidden />}
          label="Pour vous"
          onNavigate={onNavigate}
        />
        <NavItem
          to="/onboarding"
          icon={<ClipboardList className="size-4" aria-hidden />}
          label="Questionnaire"
          onNavigate={onNavigate}
        />

        <Separator className="my-3" />
        <p className="px-3 pb-2 text-xs font-medium text-muted-foreground">
          Explorer
        </p>
        <NavItem
          to="/app/papers"
          icon={<Library className="size-4" aria-hidden />}
          label="Catalogue"
          onNavigate={onNavigate}
        />
        <NavItem
          to="/app/favorites"
          icon={<Heart className="size-4" aria-hidden />}
          label="Favoris"
          onNavigate={onNavigate}
        />
        <NavItem
          to="/app/profile"
          icon={<UserRound className="size-4" aria-hidden />}
          label="Mon profil"
          onNavigate={onNavigate}
        />
        {user?.role === 'admin' && (
          <>
            <Separator className="my-3" />
            <p className="px-3 pb-2 text-xs font-medium text-muted-foreground">
              Administration
            </p>
            <NavItem
              to="/admin/experiments"
              icon={<FlaskConical className="size-4" aria-hidden />}
              label="Expériences"
              onNavigate={onNavigate}
            />
          </>
        )}
      </nav>

      <div className="border-t border-sidebar-border p-3">
        <div className="flex items-center gap-3 rounded-md bg-sidebar-accent/60 p-3">
          <span className="flex size-9 shrink-0 items-center justify-center rounded-full bg-primary text-xs font-medium text-primary-foreground">
            {initials(user?.display_name ?? 'Utilisateur')}
          </span>
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-medium">{user?.display_name}</p>
            <p className="truncate text-xs text-muted-foreground">
              {user?.email}
            </p>
          </div>
          <Button
            variant="ghost"
            size="icon"
            className="size-8"
            onClick={() => void handleLogout()}
            aria-label="Se déconnecter"
          >
            <LogOut className="size-4" aria-hidden />
          </Button>
        </div>

        {isMockMode && <AlertDialog>
          <AlertDialogTrigger asChild>
            <Button
              variant="ghost"
              size="sm"
              className="mt-2 w-full justify-start text-muted-foreground"
            >
              <RotateCcw className="size-4" aria-hidden />
              Réinitialiser la démo
            </Button>
          </AlertDialogTrigger>
          <AlertDialogContent>
            <AlertDialogHeader>
              <AlertDialogTitle>Réinitialiser la démonstration ?</AlertDialogTitle>
              <AlertDialogDescription>
                Cela supprime le compte mock, les évaluations, les favoris et la
                session d’onboarding. L’action est irréversible.
              </AlertDialogDescription>
            </AlertDialogHeader>
            <AlertDialogFooter>
              <AlertDialogCancel>Annuler</AlertDialogCancel>
              <AlertDialogAction onClick={resetDemo}>
                Réinitialiser
              </AlertDialogAction>
            </AlertDialogFooter>
          </AlertDialogContent>
        </AlertDialog>}

        <p className="mt-2 px-3 text-[11px] text-muted-foreground">
          {isMockMode ? "Données de démonstration · mock-v1" : "Catalogue scientifique · API connectée"}
        </p>
      </div>
    </div>
  )
}

function pageTitle(pathname: string) {
  if (pathname.startsWith('/admin')) return 'Administration'
  if (pathname.startsWith('/app/papers/')) return 'Article'
  if (pathname === '/app/papers') return 'Catalogue'
  if (pathname === '/app/favorites') return 'Favoris'
  if (pathname === '/app/profile') return 'Profil'
  return 'Pour vous'
}

export function AppShell() {
  const [mobileOpen, setMobileOpen] = useState(false)
  const location = useLocation()
  const navigate = useNavigate()
  const { user } = useAuth()

  useEffect(() => {
    if (!mobileOpen) return
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') setMobileOpen(false)
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [mobileOpen])

  useEffect(() => {
    window.scrollTo({ top: 0 })
  }, [location.pathname])

  const title = pageTitle(location.pathname)

  function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const value = String(new FormData(event.currentTarget).get('q') ?? '').trim()
    navigate(value ? `/app/papers?q=${encodeURIComponent(value)}` : '/app/papers')
  }

  const headerQuery =
    location.pathname === '/app/papers'
      ? (new URLSearchParams(location.search).get('q') ?? '')
      : ''

  return (
    <div className="min-h-svh lg:grid lg:grid-cols-[240px_1fr]">
      <SkipLink />
      <aside className="sticky top-0 hidden h-svh border-r border-sidebar-border bg-sidebar lg:block">
        <SidebarContent />
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <button
            type="button"
            aria-label="Fermer le menu"
            className="absolute inset-0 bg-black/40"
            onClick={() => setMobileOpen(false)}
          />
          <div
            id="mobile-navigation"
            role="dialog"
            aria-modal="true"
            aria-label="Menu de navigation"
            className="relative h-full w-72 border-r border-sidebar-border bg-sidebar shadow-xl"
          >
            <div className="flex justify-end p-2">
              <Button
                variant="ghost"
                size="icon"
                onClick={() => setMobileOpen(false)}
                aria-label="Fermer le menu"
              >
                <X className="size-4" aria-hidden />
              </Button>
            </div>
            <SidebarContent onNavigate={() => setMobileOpen(false)} />
          </div>
        </div>
      )}

      <div className="flex min-h-svh flex-col">
        <header className="sticky top-0 z-30 flex items-center justify-between gap-4 border-b border-border/80 bg-background/85 px-4 py-3 backdrop-blur lg:px-8">
          <div className="flex items-center gap-3">
            <Button
              variant="ghost"
              size="icon"
              className="lg:hidden"
              onClick={() => setMobileOpen(true)}
              aria-label="Ouvrir le menu"
              aria-expanded={mobileOpen}
              aria-controls="mobile-navigation"
            >
              <Menu className="size-5" aria-hidden />
            </Button>
            <div className="lg:hidden">
              <Logo compact />
            </div>
            <div className="hidden lg:block">
              <p className="text-xs text-muted-foreground">Espace personnel</p>
              <h1 className="font-serif text-lg leading-tight">{title}</h1>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <form
              className="relative hidden md:block"
              role="search"
              onSubmit={handleSearch}
            >
              <Search
                className="pointer-events-none absolute top-1/2 left-2.5 size-4 -translate-y-1/2 text-muted-foreground"
                aria-hidden
              />
              <Input
                key={`${location.pathname}:${headerQuery}`}
                name="q"
                defaultValue={headerQuery}
                placeholder="Rechercher un article…"
                aria-label="Rechercher dans le catalogue"
                className="h-9 w-52 pl-8 lg:w-64"
              />
            </form>
            <Badge variant="outline" className="hidden sm:inline-flex">
              {isMockMode ? "Mode démo" : "Mode hybride"}
            </Badge>
            <span className="flex size-8 items-center justify-center rounded-full bg-primary text-xs font-medium text-primary-foreground lg:hidden">
              {initials(user?.display_name ?? 'Utilisateur')}
            </span>
          </div>
        </header>

        <main id="contenu" tabIndex={-1} className="flex-1">
          <div className="mx-auto w-full max-w-5xl px-5 py-8 sm:px-8 lg:py-10">
            <Outlet />
          </div>
        </main>

        <footer className="border-t border-border/70 px-5 py-4 text-xs text-muted-foreground sm:px-8">
          <div className="mx-auto max-w-5xl">
            {isMockMode ? "Prototype académique · scores mock-v1 · aucune donnée réelle" : "Prototype académique · recommandation scientifique personnalisée"}
          </div>
        </footer>
      </div>
    </div>
  )
}
