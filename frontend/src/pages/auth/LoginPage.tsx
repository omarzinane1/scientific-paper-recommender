import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { AuthShell } from '@/components/layouts/AuthShell'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { useAuth } from '@/features/auth/auth-context'
import { ApiError } from '@/services/api'

interface FieldErrors {
  email?: string
  password?: string
}

const DEMO_EMAIL = 'demo@research.dev'
const DEMO_PASSWORD = 'demo-password-123'

export function LoginPage() {
  const { user, login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [errors, setErrors] = useState<FieldErrors>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  if (user) {
    return (
      <Navigate
        to={
          user.onboarding_completed ? '/app/recommendations' : '/onboarding'
        }
        replace
      />
    )
  }

  const from = (location.state as { from?: string } | null)?.from
  const redirectAfterLogin =
    from && from.startsWith('/') && from !== '/login' && from !== '/register'
      ? from
      : null

  function fillDemo() {
    setEmail(DEMO_EMAIL)
    setPassword(DEMO_PASSWORD)
    setErrors({})
    setFormError(null)
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const nextErrors: FieldErrors = {}
    if (!email.trim()) nextErrors.email = 'Email requis.'
    if (!password) nextErrors.password = 'Mot de passe requis.'
    setErrors(nextErrors)
    if (Object.keys(nextErrors).length > 0) return

    setSubmitting(true)
    setFormError(null)
    try {
      const nextUser = await login(email, password)
      navigate(
        redirectAfterLogin ??
          (nextUser.onboarding_completed
            ? '/app/recommendations'
            : '/onboarding'),
        { replace: true },
      )
    } catch (error) {
      if (error instanceof ApiError) {
        setFormError(error.message)
        if (error.fields) setErrors(error.fields)
      } else {
        setFormError('Connexion impossible. Réessayez.')
      }
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <AuthShell
      title="Se connecter"
      description="Reprenez votre questionnaire ou consultez votre sélection personnalisée."
      footer={
        <p>
          Pas encore de compte ?{' '}
          <Link to="/register" className="font-medium text-primary hover:underline">
            Créer un compte
          </Link>
        </p>
      }
    >
      <div className="mb-5 rounded-md border border-border bg-secondary/60 p-4 text-sm leading-6 text-muted-foreground">
        <p className="font-medium text-foreground">Compte de démonstration</p>
        <p>
          {DEMO_EMAIL} · {DEMO_PASSWORD}
        </p>
        <p className="mt-1 text-xs">
          La démo accepte tout email et mot de passe non vides.
        </p>
        <Button
          type="button"
          variant="outline"
          size="sm"
          className="mt-3"
          onClick={fillDemo}
        >
          Remplir le formulaire
        </Button>
      </div>

      <form className="space-y-5" onSubmit={handleSubmit} noValidate>
        <div className="space-y-2">
          <Label htmlFor="email">Email</Label>
          <Input
            id="email"
            type="email"
            autoComplete="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            aria-invalid={Boolean(errors.email)}
            aria-describedby={errors.email ? 'email-error' : undefined}
            placeholder="vous@exemple.fr"
          />
          {errors.email && (
            <p id="email-error" className="text-sm text-destructive">
              {errors.email}
            </p>
          )}
        </div>

        <div className="space-y-2">
          <Label htmlFor="password">Mot de passe</Label>
          <Input
            id="password"
            type="password"
            autoComplete="current-password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            aria-invalid={Boolean(errors.password)}
            aria-describedby={errors.password ? 'password-error' : undefined}
          />
          {errors.password && (
            <p id="password-error" className="text-sm text-destructive">
              {errors.password}
            </p>
          )}
        </div>

        {formError && (
          <p
            className="rounded-md border border-destructive/30 bg-destructive/5 px-3 py-2 text-sm text-destructive"
            role="alert"
          >
            {formError}
          </p>
        )}

        <Button type="submit" className="w-full" disabled={submitting}>
          {submitting ? 'Connexion…' : 'Se connecter'}
        </Button>
      </form>
    </AuthShell>
  )
}
