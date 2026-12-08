import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { AuthShell } from '@/components/layouts/AuthShell'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { useAuth } from '@/features/auth/auth-context'
import { ApiError } from '@/services/api'

interface FieldErrors {
  display_name?: string
  email?: string
  password?: string
  consent?: string
}

export function RegisterPage() {
  const { user, register } = useAuth()
  const navigate = useNavigate()
  const [displayName, setDisplayName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [consent, setConsent] = useState(false)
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

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const nextErrors: FieldErrors = {}
    if (displayName.trim().length < 2) {
      nextErrors.display_name = 'Indiquez au moins 2 caractères.'
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      nextErrors.email = 'Format d’email invalide.'
    }
    if (password.length < 12) {
      nextErrors.password =
        'Le mot de passe doit contenir au moins 12 caractères.'
    }
    if (!consent) {
      nextErrors.consent = 'Le consentement est nécessaire pour continuer.'
    }
    setErrors(nextErrors)
    if (Object.keys(nextErrors).length > 0) return

    setSubmitting(true)
    setFormError(null)
    try {
      await register(displayName, email, password)
      navigate('/onboarding', { replace: true })
    } catch (error) {
      if (error instanceof ApiError) {
        setFormError(error.message)
        if (error.fields) setErrors(error.fields)
      } else {
        setFormError('Inscription impossible. Réessayez.')
      }
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <AuthShell
      title="Créer un compte"
      description="Un compte de démonstration suffit pour lancer le questionnaire et voir la sélection personnalisée."
      footer={
        <p>
          Déjà un compte ?{' '}
          <Link to="/login" className="font-medium text-primary hover:underline">
            Se connecter
          </Link>
        </p>
      }
    >
      <form className="space-y-5" onSubmit={handleSubmit} noValidate>
        <div className="space-y-2">
          <Label htmlFor="display-name">Nom affiché</Label>
          <Input
            id="display-name"
            autoComplete="name"
            value={displayName}
            onChange={(event) => setDisplayName(event.target.value)}
            aria-invalid={Boolean(errors.display_name)}
            aria-describedby={
              errors.display_name ? 'display-name-error' : undefined
            }
            placeholder="Camille Martin"
          />
          {errors.display_name && (
            <p id="display-name-error" className="text-sm text-destructive">
              {errors.display_name}
            </p>
          )}
        </div>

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
            autoComplete="new-password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            aria-invalid={Boolean(errors.password)}
            aria-describedby={
              errors.password ? 'password-error' : 'password-hint'
            }
          />
          <p id="password-hint" className="text-xs text-muted-foreground">
            12 caractères minimum. Le stockage reste local à la démonstration.
          </p>
          {errors.password && (
            <p id="password-error" className="text-sm text-destructive">
              {errors.password}
            </p>
          )}
        </div>

        <div className="space-y-2">
          <div className="flex items-start gap-3">
            <input
              id="consent"
              type="checkbox"
              checked={consent}
              onChange={(event) => setConsent(event.target.checked)}
              className="mt-1 size-4 rounded border-input accent-primary"
              aria-invalid={Boolean(errors.consent)}
              aria-describedby={errors.consent ? 'consent-error' : undefined}
            />
            <Label htmlFor="consent" className="font-normal leading-6">
              J’accepte la notice de confidentialité et le traitement local des
              données de démonstration.
            </Label>
          </div>
          {errors.consent && (
            <p id="consent-error" className="text-sm text-destructive">
              {errors.consent}
            </p>
          )}
        </div>

        <details className="rounded-md border border-border bg-secondary/50 p-3 text-sm text-muted-foreground">
          <summary className="cursor-pointer font-medium text-foreground">
            Lire la notice
          </summary>
          <p className="mt-2 leading-6">
            Ce prototype enregistre le compte, les évaluations et la session
            d’onboarding dans le stockage local du navigateur. Aucune donnée
            n’est envoyée à un serveur. La réinitialisation de la démo efface ces
            données.
          </p>
        </details>

        {formError && (
          <p
            className="rounded-md border border-destructive/30 bg-destructive/5 px-3 py-2 text-sm text-destructive"
            role="alert"
          >
            {formError}
          </p>
        )}

        <Button type="submit" className="w-full" disabled={submitting}>
          {submitting ? 'Création…' : 'Créer mon compte'}
        </Button>
      </form>
    </AuthShell>
  )
}
