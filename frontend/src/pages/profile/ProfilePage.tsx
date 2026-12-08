import { useCallback, useState } from 'react'
import {
  ArrowRight,
  ClipboardList,
  Heart,
  LogOut,
  Mail,
  ShieldCheck,
  Trash2,
  UserRound,
} from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import { ErrorState } from '@/components/common/ErrorState'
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
import { Skeleton } from '@/components/ui/skeleton'
import { useAuth } from '@/features/auth/auth-context'
import { useAsync } from '@/hooks/useAsync'
import { api } from '@/services/api'
import { initials } from '@/lib/utils'

function toMessage(error: unknown) {
  return error instanceof Error ? error.message : 'Une erreur est survenue.'
}

export function ProfilePage() {
  const { user, logout, deleteAccount } = useAuth()
  const navigate = useNavigate()
  const load = useCallback(() => api.profile.get(), [])
  const { data, loading, error, refetch } = useAsync(load, 'profile')
  const [busy, setBusy] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)

  async function handleLogout() {
    await logout()
    navigate('/')
  }

  async function handleDelete() {
    setBusy(true)
    setActionError(null)
    try {
      await deleteAccount()
      navigate('/')
    } catch (deleteError) {
      setActionError(toMessage(deleteError))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="mx-auto max-w-3xl">
      <header className="border-b border-border pb-6">
        <p className="text-sm text-muted-foreground">Compte</p>
        <h1 className="mt-1 font-serif text-3xl sm:text-4xl">Mon profil</h1>
        <p className="mt-3 text-sm leading-6 text-muted-foreground">
          Consultez les intérêts dérivés de vos évaluations et gérez votre
          compte de démonstration.
        </p>
      </header>

      <section className="mt-6 rounded-lg border border-border bg-card p-5 sm:p-6">
        <div className="flex items-start gap-4">
          <span className="flex size-12 shrink-0 items-center justify-center rounded-full bg-primary text-sm font-medium text-primary-foreground">
            {initials(user?.display_name ?? 'Utilisateur')}
          </span>
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="font-serif text-xl">
                {user?.display_name ?? 'Utilisateur'}
              </h2>
              <Badge variant={user?.role === 'admin' ? 'accent' : 'secondary'}>
                {user?.role === 'admin' ? 'Administrateur' : 'Utilisateur'}
              </Badge>
            </div>
            <p className="mt-1 flex items-center gap-1.5 text-sm text-muted-foreground">
              <Mail className="size-3.5" aria-hidden />
              {user?.email}
            </p>
            <p className="mt-2 text-xs text-muted-foreground">
              {user?.onboarding_completed
                ? 'Questionnaire initial terminé.'
                : 'Questionnaire initial à compléter.'}
            </p>
          </div>
        </div>
      </section>

      <section className="mt-5 rounded-lg border border-border bg-card p-5 sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-serif text-xl">Centres d’intérêt dérivés</h2>
          {data && (
            <Badge variant="outline">modèle {data.model_version}</Badge>
          )}
        </div>

        {loading && (
          <div className="mt-4 space-y-3" aria-busy="true" aria-live="polite">
            <span className="sr-only">Chargement du profil…</span>
            <Skeleton className="h-4 w-2/3" />
            <div className="flex gap-2">
              <Skeleton className="h-6 w-20 rounded-full" />
              <Skeleton className="h-6 w-24 rounded-full" />
              <Skeleton className="h-6 w-16 rounded-full" />
            </div>
          </div>
        )}

        {!loading && error && (
          <div className="mt-4">
            <ErrorState
              title="Le profil n’a pas pu être chargé."
              description={toMessage(error)}
              onRetry={refetch}
            />
          </div>
        )}

        {!loading && !error && data && (
          <div className="mt-4">
            {data.interests.length > 0 ? (
              <ul className="flex flex-wrap gap-2" aria-label="Intérêts dérivés">
                {data.interests.map((interest) => (
                  <li key={interest}>
                    <Badge variant="secondary">{interest}</Badge>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm leading-6 text-muted-foreground">
                Aucun intérêt dérivé pour le moment. Répondez à quelques
                questions pour alimenter le profil.
              </p>
            )}
            <p className="mt-4 text-xs leading-5 text-muted-foreground">
              Les intérêts proviennent uniquement des réponses « pertinent ».
              Les passages et les réponses négatives ne sont pas transformés en
              préférences positives.
            </p>
            <Button asChild variant="outline" size="sm" className="mt-4">
              <Link to="/onboarding">
                <ClipboardList aria-hidden />
                {user?.onboarding_completed
                  ? 'Revoir le questionnaire'
                  : 'Compléter le questionnaire'}
              </Link>
            </Button>
          </div>
        )}
      </section>

      <section className="mt-5 rounded-lg border border-border bg-card p-5 sm:p-6">
        <h2 className="font-serif text-xl">Articles sauvegardés</h2>
        <p className="mt-2 text-sm leading-6 text-muted-foreground">
          Votre bibliothèque personnelle regroupe les articles ajoutés aux
          favoris.
        </p>
        <Button asChild variant="outline" size="sm" className="mt-4">
          <Link to="/app/favorites">
            <Heart aria-hidden />
            Ouvrir mes favoris
            <ArrowRight aria-hidden />
          </Link>
        </Button>
      </section>

      <section className="mt-5 rounded-lg border border-border bg-card p-5 sm:p-6">
        <h2 className="font-serif text-xl">Actions du compte</h2>
        <div className="mt-4 flex flex-wrap gap-2">
          <Button
            type="button"
            variant="outline"
            onClick={() => void handleLogout()}
          >
            <LogOut aria-hidden />
            Se déconnecter
          </Button>
          <Button asChild variant="ghost">
            <Link to="/app/recommendations">
              <UserRound aria-hidden />
              Retour à mon espace
            </Link>
          </Button>
        </div>
        <p className="mt-3 text-xs leading-5 text-muted-foreground">
          La déconnexion conserve les données locales. La démonstration complète
          peut être effacée depuis la barre latérale.
        </p>
      </section>

      <section className="mt-5 rounded-lg border border-destructive/30 bg-destructive/5 p-5 sm:p-6">
        <h2 className="flex items-center gap-2 font-serif text-xl text-destructive">
          <Trash2 className="size-5" aria-hidden />
          Supprimer le compte
        </h2>
        <p className="mt-2 text-sm leading-6 text-muted-foreground">
          Cette action efface le compte de démonstration, les évaluations, la
          session d’onboarding et les favoris stockés dans ce navigateur.
        </p>

        {actionError && (
          <p
            className="mt-3 rounded-md border border-destructive/30 bg-card px-3 py-2 text-sm text-destructive"
            role="alert"
          >
            {actionError}
          </p>
        )}

        <AlertDialog>
          <AlertDialogTrigger asChild>
            <Button
              type="button"
              variant="destructive"
              size="sm"
              className="mt-4"
              disabled={busy}
            >
              <Trash2 aria-hidden />
              Supprimer mon compte
            </Button>
          </AlertDialogTrigger>
          <AlertDialogContent>
            <AlertDialogHeader>
              <AlertDialogTitle>Supprimer le compte ?</AlertDialogTitle>
              <AlertDialogDescription>
                Toutes les données locales de démonstration seront effacées.
                Cette action est irréversible.
              </AlertDialogDescription>
            </AlertDialogHeader>
            <AlertDialogFooter>
              <AlertDialogCancel>Annuler</AlertDialogCancel>
              <AlertDialogAction
                disabled={busy}
                onClick={(event) => {
                  event.preventDefault()
                  void handleDelete()
                }}
              >
                {busy ? 'Suppression…' : 'Supprimer définitivement'}
              </AlertDialogAction>
            </AlertDialogFooter>
          </AlertDialogContent>
        </AlertDialog>
      </section>

      <p className="mt-6 flex items-center gap-2 text-xs text-muted-foreground">
        <ShieldCheck className="size-4" aria-hidden />
        Vous ne voyez que les données de votre propre compte de démonstration.
      </p>
    </div>
  )
}
