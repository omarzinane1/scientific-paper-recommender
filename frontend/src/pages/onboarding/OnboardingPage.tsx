import { useCallback, useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import {
  ArrowRight,
  Check,
  ChevronDown,
  ExternalLink,
  Loader2,
  LogOut,
  RotateCcw,
} from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import { ErrorState } from '@/components/common/ErrorState'
import { Logo } from '@/components/common/Logo'
import { FeedbackButtons } from '@/components/papers/FeedbackButtons'
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { Progress } from '@/components/ui/progress'
import { Separator } from '@/components/ui/separator'
import { Skeleton } from '@/components/ui/skeleton'
import { useAuth } from '@/features/auth/auth-context'
import { api } from '@/services/api'
import type {
  AnswerValue,
  OnboardingSession,
  Question,
  RatingValue,
} from '@/services/api/types'
import { cn, formatDate } from '@/lib/utils'

const BUDGETS = [0, 3, 5, 10, 20]

function toMessage(error: unknown) {
  return error instanceof Error
    ? error.message
    : 'Une erreur inattendue est survenue.'
}

interface OnboardingSnapshot {
  session: OnboardingSession | null
  question: Question | null
}

async function fetchOnboarding(): Promise<OnboardingSnapshot> {
  const current = await api.onboarding.current()
  if (!current) return { session: null, question: null }
  if (current.status === 'completed') {
    return { session: current, question: null }
  }
  const next = await api.onboarding.next(current.id)
  return { session: next.session, question: next.question }
}

function BudgetPicker({
  value,
  onChange,
  disabled = false,
}: {
  value: number
  onChange: (value: number) => void
  disabled?: boolean
}) {
  return (
    <div
      className="grid grid-cols-5 gap-2"
      role="group"
      aria-label="Budget de questions"
    >
      {BUDGETS.map((option) => (
        <button
          key={option}
          type="button"
          disabled={disabled}
          onClick={() => onChange(option)}
          aria-pressed={value === option}
          className={cn(
            'rounded-md border px-2 py-3 text-center transition-colors disabled:opacity-50',
            value === option
              ? 'border-primary bg-primary text-primary-foreground'
              : 'border-border bg-card hover:bg-secondary/60',
          )}
        >
          <span className="block font-serif text-xl">{option}</span>
          <span className="block text-[11px] opacity-80">
            {option === 0 ? 'aucune' : 'questions'}
          </span>
        </button>
      ))}
    </div>
  )
}

function StartContent({
  budget,
  onBudgetChange,
  onStart,
  busy,
}: {
  budget: number
  onBudgetChange: (value: number) => void
  onStart: () => void
  busy: boolean
}) {
  return (
    <div className="mx-auto max-w-2xl">
      <p className="text-sm text-muted-foreground">Avant de commencer</p>
      <h1 className="mt-2 font-serif text-3xl">
        Combien de questions souhaitez-vous ?
      </h1>
      <p className="mt-3 text-sm leading-6 text-muted-foreground">
        Chaque question présente un article. Vous répondez pertinent, non
        pertinent, ou vous passez. Un passage consomme le budget sans créer de
        préférence négative.
      </p>

      <div className="mt-8">
        <Label className="mb-3">Budget de questions</Label>
        <BudgetPicker value={budget} onChange={onBudgetChange} disabled={busy} />
        <p className="mt-3 text-xs leading-5 text-muted-foreground">
          0 affiche directement les recommandations générales, sans
          questionnaire. Le budget par défaut du prototype est de 5 questions.
        </p>
      </div>

      <Button
        type="button"
        size="lg"
        className="mt-6"
        onClick={onStart}
        disabled={busy}
      >
        {busy ? (
          <>
            <Loader2 className="animate-spin" aria-hidden />
            Préparation…
          </>
        ) : (
          <>
            {budget === 0
              ? 'Voir mes recommandations'
              : 'Commencer le questionnaire'}
            <ArrowRight aria-hidden />
          </>
        )}
      </Button>
    </div>
  )
}

function QuestionContent({
  session,
  question,
  busy,
  notice,
  error,
  onRate,
  onSkip,
  onFinishRequest,
  onRetry,
}: {
  session: OnboardingSession
  question: Question
  busy: boolean
  notice: string | null
  error: string | null
  onRate: (value: RatingValue) => Promise<void>
  onSkip: () => Promise<void>
  onFinishRequest: () => void
  onRetry: () => void
}) {
  const progress =
    session.budget > 0
      ? Math.min(100, (session.asked_count / session.budget) * 100)
      : 0

  return (
    <div className="mx-auto max-w-3xl">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-sm text-muted-foreground">
            Question {question.position} / {session.budget}
          </p>
          <h1 className="mt-1 font-serif text-2xl sm:text-3xl">
            Cet article correspond-il à vos intérêts ?
          </h1>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={onFinishRequest}
          disabled={busy}
        >
          Terminer maintenant
        </Button>
      </div>

      <Progress
        className="mt-4"
        value={progress}
        aria-label="Progression du questionnaire"
      />
      <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground">
        <span>{session.asked_count} question(s) présentée(s)</span>
        <span>{session.usable_count} réponse(s) exploitable(s)</span>
        <span>{session.answered_count} réponse(s) confirmée(s)</span>
      </div>

      <article className="mt-6 rounded-lg border border-border bg-card p-6 sm:p-8">
        <div className="flex flex-wrap items-center gap-x-3 gap-y-2 text-xs text-muted-foreground">
          <Badge variant="secondary">{question.paper.categories[0]}</Badge>
          <span>{formatDate(question.paper.published_at)}</span>
          <a
            href={question.paper.source_url}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1 hover:text-foreground"
          >
            arXiv
            <ExternalLink className="size-3" aria-hidden />
          </a>
          <span className="ml-auto rounded-full border border-border px-2 py-0.5">
            {session.model_version}
          </span>
        </div>

        <h2 className="mt-4 text-balance font-serif text-2xl leading-tight sm:text-3xl">
          {question.paper.title}
        </h2>
        <p className="mt-2 text-sm text-muted-foreground">
          {question.paper.authors.join(', ')}
        </p>

        <details className="group mt-5">
          <summary className="flex w-fit cursor-pointer items-center gap-2 rounded-sm text-sm font-medium text-primary">
            Lire le résumé
            <ChevronDown
              className="size-4 transition-transform group-open:rotate-180"
              aria-hidden
            />
          </summary>
          <p className="mt-3 text-sm leading-7 text-muted-foreground">
            {question.paper.abstract}
          </p>
        </details>

        <Separator className="my-6" />

        <p className="text-sm font-medium">
          Cet article correspond-il à vos intérêts ?
        </p>
        <div className="mt-3">
          <FeedbackButtons
            size="default"
            value={null}
            onRate={onRate}
            onSkip={onSkip}
            disabled={busy}
          />
        </div>
        <p className="mt-3 text-xs leading-5 text-muted-foreground">
          Un passage consomme une question mais n’enregistre aucune préférence
          négative.
        </p>
      </article>

      {notice && (
        <p
          className="mt-4 text-sm text-muted-foreground"
          role="status"
          aria-live="polite"
        >
          {notice}
        </p>
      )}
      {error && (
        <div className="mt-4">
          <ErrorState
            title="La question n’a pas pu être enregistrée."
            description={error}
            onRetry={onRetry}
          />
        </div>
      )}

      <div className="mt-6 flex justify-end">
        <Button variant="ghost" size="sm" asChild>
          <Link to="/app/recommendations">Reprendre plus tard</Link>
        </Button>
      </div>
    </div>
  )
}

function CompletedContent({
  session,
  budget,
  onBudgetChange,
  onRestart,
  busy,
  error,
}: {
  session: OnboardingSession
  budget: number
  onBudgetChange: (value: number) => void
  onRestart: () => void
  busy: boolean
  error: string | null
}) {
  return (
    <div className="mx-auto max-w-2xl">
      <span className="flex size-12 items-center justify-center rounded-full bg-accent text-accent-foreground">
        <Check className="size-6" aria-hidden />
      </span>
      <h1 className="mt-5 font-serif text-3xl">Questionnaire terminé</h1>
      <p className="mt-3 text-sm leading-6 text-muted-foreground">
        Votre profil est prêt. Les réponses exploitables ont ajusté la
        sélection. Les articles passés n’ont pas créé de préférence négative.
      </p>

      <dl className="mt-8 grid grid-cols-3 gap-4 border-y border-border py-5 text-sm">
        <div>
          <dt className="text-muted-foreground">Questions posées</dt>
          <dd className="mt-1 font-serif text-2xl">{session.asked_count}</dd>
        </div>
        <div>
          <dt className="text-muted-foreground">Réponses</dt>
          <dd className="mt-1 font-serif text-2xl">{session.answered_count}</dd>
        </div>
        <div>
          <dt className="text-muted-foreground">Exploitables</dt>
          <dd className="mt-1 font-serif text-2xl">{session.usable_count}</dd>
        </div>
      </dl>

      {session.usable_count === 0 && (
        <p className="mt-4 rounded-md border border-border bg-secondary/60 px-3 py-2 text-sm leading-6 text-muted-foreground">
          Aucune réponse exploitable n’a été enregistrée. Les recommandations
          restent générales et s’appuient sur le modèle de pertinence général.
        </p>
      )}

      <div className="mt-8 flex flex-wrap gap-3">
        <Button asChild size="lg">
          <Link to="/app/recommendations">
            Voir mes recommandations
            <ArrowRight aria-hidden />
          </Link>
        </Button>
        <Button
          type="button"
          variant="outline"
          size="lg"
          onClick={onRestart}
          disabled={busy}
        >
          <RotateCcw aria-hidden />
          {busy ? 'Préparation…' : 'Recommencer'}
        </Button>
      </div>

      <div className="mt-8 border-t border-border pt-6">
        <Label className="mb-3">Budget pour une nouvelle session</Label>
        <BudgetPicker value={budget} onChange={onBudgetChange} disabled={busy} />
      </div>

      {error && (
        <p
          className="mt-4 rounded-md border border-destructive/30 bg-destructive/5 px-3 py-2 text-sm text-destructive"
          role="alert"
        >
          {error}
        </p>
      )}
    </div>
  )
}

function ReadyContent({
  session,
  onFinish,
  busy,
  error,
}: {
  session: OnboardingSession
  onFinish: () => void
  busy: boolean
  error: string | null
}) {
  return (
    <div className="mx-auto max-w-xl">
      <h1 className="font-serif text-3xl">Le budget est atteint</h1>
      <p className="mt-3 text-sm leading-6 text-muted-foreground">
        {session.asked_count} question(s) ont été présentées. Terminez pour
        calculer la sélection personnalisée.
      </p>
      <Button className="mt-6" size="lg" onClick={onFinish} disabled={busy}>
        {busy ? (
          <>
            <Loader2 className="animate-spin" aria-hidden />
            Finalisation…
          </>
        ) : (
          <>
            Voir mes recommandations
            <ArrowRight aria-hidden />
          </>
        )}
      </Button>
      {error && (
        <p
          className="mt-4 rounded-md border border-destructive/30 bg-destructive/5 px-3 py-2 text-sm text-destructive"
          role="alert"
        >
          {error}
        </p>
      )}
    </div>
  )
}

export function OnboardingPage() {
  const { user, logout, refresh } = useAuth()
  const navigate = useNavigate()
  const [session, setSession] = useState<OnboardingSession | null>(null)
  const [question, setQuestion] = useState<Question | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [budget, setBudget] = useState(5)
  const [busy, setBusy] = useState(false)
  const [finishOpen, setFinishOpen] = useState(false)

  const load = useCallback(async () => {
    try {
      const result = await fetchOnboarding()
      setSession(result.session)
      setQuestion(result.question)
      setError(null)
    } catch (loadError) {
      setError(toMessage(loadError))
    } finally {
      setLoading(false)
    }
  }, [])

  const reload = useCallback(() => {
    setLoading(true)
    setError(null)
    void load()
  }, [load])

  useEffect(() => {
    let active = true
    fetchOnboarding().then(
      (result) => {
        if (!active) return
        setSession(result.session)
        setQuestion(result.question)
        setLoading(false)
      },
      (loadError: unknown) => {
        if (!active) return
        setError(toMessage(loadError))
        setLoading(false)
      },
    )
    return () => {
      active = false
    }
  }, [])

  async function start() {
    setBusy(true)
    setError(null)
    try {
      const nextSession = await api.onboarding.start(budget)
      setSession(nextSession)
      if (nextSession.status === 'completed') {
        await refresh()
        navigate('/app/recommendations', { replace: true })
        return
      }
      const next = await api.onboarding.next(nextSession.id)
      setSession(next.session)
      setQuestion(next.question)
    } catch (startError) {
      setError(toMessage(startError))
    } finally {
      setBusy(false)
    }
  }

  async function submitAnswer(value: AnswerValue) {
    if (!session || !question) return
    setBusy(true)
    setError(null)
    setNotice(null)
    try {
      const answered = await api.onboarding.answer(
        session.id,
        question.id,
        value,
      )
      setSession(answered.session)
      setNotice(
        value === 'skip'
          ? 'Question passée. Aucune préférence négative enregistrée.'
          : 'Préférence enregistrée. La sélection s’affine.',
      )
      const next = await api.onboarding.next(session.id)
      setSession(next.session)
      setQuestion(next.question)
      if (!next.question) {
        await api.onboarding.complete(session.id)
        await refresh()
        navigate('/app/recommendations', { replace: true })
      }
    } catch (answerError) {
      setError(toMessage(answerError))
    } finally {
      setBusy(false)
    }
  }

  async function finish() {
    if (!session) return
    setBusy(true)
    setError(null)
    try {
      await api.onboarding.complete(session.id)
      await refresh()
      navigate('/app/recommendations', { replace: true })
    } catch (finishError) {
      setError(toMessage(finishError))
    } finally {
      setBusy(false)
      setFinishOpen(false)
    }
  }

  async function restart() {
    setBusy(true)
    setError(null)
    setNotice(null)
    try {
      const nextSession = await api.onboarding.start(budget)
      setSession(nextSession)
      if (nextSession.status === 'completed') {
        await refresh()
        navigate('/app/recommendations', { replace: true })
        return
      }
      const next = await api.onboarding.next(nextSession.id)
      setSession(next.session)
      setQuestion(next.question)
    } catch (restartError) {
      setError(toMessage(restartError))
    } finally {
      setBusy(false)
    }
  }

  async function handleLogout() {
    await logout()
    navigate('/')
  }

  let content: ReactNode
  if (loading) {
    content = (
      <div className="mx-auto max-w-3xl space-y-5">
        <Skeleton className="h-4 w-32" />
        <Skeleton className="h-10 w-4/5" />
        <Skeleton className="h-2 w-full" />
        <Skeleton className="h-72 w-full rounded-lg" />
      </div>
    )
  } else if (error && !session) {
    content = (
      <ErrorState
        title="Le questionnaire n’a pas pu être chargé."
        description={error}
        onRetry={reload}
      />
    )
  } else if (!session) {
    content = (
      <StartContent
        budget={budget}
        onBudgetChange={setBudget}
        onStart={() => void start()}
        busy={busy}
      />
    )
  } else if (session.status === 'completed') {
    content = (
      <CompletedContent
        session={session}
        budget={budget}
        onBudgetChange={setBudget}
        onRestart={() => void restart()}
        busy={busy}
        error={error}
      />
    )
  } else if (question) {
    content = (
      <QuestionContent
        session={session}
        question={question}
        busy={busy}
        notice={notice}
        error={error}
        onRate={async (value) => {
          await submitAnswer(value)
        }}
        onSkip={async () => {
          await submitAnswer('skip')
        }}
        onFinishRequest={() => setFinishOpen(true)}
        onRetry={reload}
      />
    )
  } else {
    content = (
      <ReadyContent
        session={session}
        onFinish={() => void finish()}
        busy={busy}
        error={error}
      />
    )
  }

  return (
    <div className="flex min-h-svh flex-col">
      <header className="border-b border-border/80 bg-background/80 backdrop-blur">
        <div className="mx-auto flex w-full max-w-4xl items-center justify-between gap-4 px-5 py-4 sm:px-6">
          <Logo />
          <div className="flex items-center gap-1 sm:gap-2">
            <span className="hidden text-sm text-muted-foreground sm:inline">
              {user?.display_name}
            </span>
            <Button asChild variant="ghost" size="sm">
              <Link to="/app/recommendations">Mon espace</Link>
            </Button>
            <Button
              variant="ghost"
              size="icon"
              onClick={() => void handleLogout()}
              aria-label="Se déconnecter"
            >
              <LogOut className="size-4" aria-hidden />
            </Button>
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-4xl flex-1 px-5 py-10 sm:px-6">
        {content}
      </main>

      <footer className="border-t border-border/70 px-5 py-4 text-xs text-muted-foreground sm:px-6">
        <div className="mx-auto max-w-4xl">
          Prototype académique · {session?.model_version ?? "Research Discovery"}
        </div>
      </footer>

      <AlertDialog open={finishOpen} onOpenChange={setFinishOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Terminer le questionnaire ?</AlertDialogTitle>
            <AlertDialogDescription>
              La question en attente sera annulée. Les réponses déjà confirmées
              sont conservées.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Continuer</AlertDialogCancel>
            <AlertDialogAction
              disabled={busy}
              onClick={(event) => {
                event.preventDefault()
                void finish()
              }}
            >
              {busy ? 'Finalisation…' : 'Terminer'}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}
