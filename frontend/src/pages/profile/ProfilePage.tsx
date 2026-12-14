import { useCallback, useState } from 'react'
import {
  ArrowRight,
  ClipboardList,
  Heart,
  History,
  LogOut,
  Mail,
  ShieldCheck,
  ThumbsDown,
  ThumbsUp,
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
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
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
  const loadHistory = useCallback(() => api.profile.history(), [])
  const {
    data: history,
    loading: historyLoading,
    error: historyError,
    refetch: refetchHistory,
  } = useAsync(loadHistory, 'profile-history')
  const [busy, setBusy] = useState(false)
  const [deletePassword, setDeletePassword] = useState('')
  const [actionError, setActionError] = useState<string | null>(null)

  async function handleLogout() {
    await logout()
    navigate('/')
  }

  async function handleDelete() {
    if (!deletePassword) {
      setActionError('Saisissez votre mot de passe pour confirmer.')
      return
    }
    setBusy(true)
    setActionError(null)
    try {
      await deleteAccount(deletePassword)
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
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="flex items-center gap-2 font-serif text-xl">
            <History className="size-5" aria-hidden />
            Historique des évaluations
          </h2>
          {history && (
            <Badge variant="outline">{history.total} évaluation(s)</Badge>
          )}
        </div>
        <p className="mt-2 text-sm leading-6 text-muted-foreground">
          Articles jugés pertinents ou non pertinents. Les passages ne sont pas
          enregistrés comme préférences négatives.
        </p>

        {historyLoading && (
          <div className="mt-4 space-y-3" aria-busy="true" aria-live="polite">
            <span className="sr-only">Chargement de l’historique…</span>
            <Skeleton className="h-5 w-3/4" />
            <Skeleton className="h-5 w-2/3" />
            <Skeleton className="h-5 w-4/5" />
          </div>
        )}

        {!historyLoading && historyError && (
          <div className="mt-4">
            <ErrorState
              title="L’historique n’a pas pu être chargé."
              description={toMessage(historyError)}
              onRetry={refetchHistory}
            />
          </div>
        )}

        {!historyLoading && !historyError && history && history.items.length === 0 && (
          <p className="mt-4 text-sm leading-6 text-muted-foreground">
            Aucune évaluation enregistrée. Utilisez les boutons « Pertinent » et
            « Non pertinent » sur les articles pour construire cet historique.
          </p>
        )}

        {!historyLoading && !historyError && history && history.items.length > 0 && (
          <ul className="mt-4 divide-y divide-border" aria-label="Évaluations enregistrées">
            {history.items.map((entry) => (
              <li
                key={entry.paper.id}
                className="flex flex-wrap items-start justify-between gap-3 py-3 first:pt-0 last:pb-0"
              >
                <div className="min-w-0 flex-1">
                  <Link
                    to={`/app/papers/${encodeURIComponent(entry.paper.id)}`}
                    className="font-serif text-base leading-snug hover:text-primary hover:underline hover:underline-offset-4"
                  >
                    {entry.paper.title}
                  </Link>
                  <p className="mt-1 text-xs text-muted-foreground">
                    {entry.paper.categories.join(', ')}
                  </p>
                </div>
                <Badge
                  variant={entry.value === 'like' ? 'secondary' : 'destructive'}
                >
                  {entry.value === 'like' ? (
                    <ThumbsUp aria-hidden />
                  ) : (
                    <ThumbsDown aria-hidden />
                  )}
                  {entry.value === 'like' ? 'Pertinent' : 'Non pertinent'}
                </Badge>
              </li>
            ))}
          </ul>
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
                Le compte, les évaluations, la session d’onboarding et les
                favoris seront supprimés. Cette action est irréversible.
              </AlertDialogDescription>
            </AlertDialogHeader>
            <div className="mt-4 grid gap-2">
              <Label htmlFor="delete-password">Mot de passe</Label>
              <Input
                id="delete-password"
                type="password"
                autoComplete="current-password"
                value={deletePassword}
                onChange={(event) => setDeletePassword(event.target.value)}
              />
            </div>
            {actionError && (
              <p
                className="mt-3 rounded-md border border-destructive/30 bg-card px-3 py-2 text-sm text-destructive"
                role="alert"
              >
                {actionError}
              </p>
            )}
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
