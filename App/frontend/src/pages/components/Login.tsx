import { useState, type FormEvent } from 'react'
import { apiUrl, getApiError, storeAuth } from '../../services/api'

interface LoginProps {
  onAuthenticated: (token: string, role: string, email: string) => void
}

interface LoginResponse {
  user?: {
    email?: string
    roles?: Array<string | { name?: string }>
  }
  response?: {
    user?: {
      authentication_token?: string
      email?: string
      roles?: Array<string | { name?: string }>
    }
  }
}

export function Login({ onAuthenticated }: LoginProps) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setError('')
    setSubmitting(true)

    try {
      const response = await fetch(apiUrl('/login'), {
        method: 'POST',
        headers: {
          Accept: 'application/json',
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ email, password }),
      })

      if (!response.ok) {
        throw new Error(await getApiError(response))
      }

      const result = await response.json() as LoginResponse
      const payload = result.response ?? result
      const token = result.response?.user?.authentication_token
      const roleEntries = payload.user?.roles ?? []
      const role = roleEntries
        .map((entry) => typeof entry === 'string' ? entry : entry.name)
        .find((entry): entry is string => Boolean(entry))
      if (!token || !role) {
        throw new Error("La connexion a échoué : jeton ou rôle absent.")
      }

      const authenticatedEmail = payload.user?.email ?? email
      storeAuth(token, role, authenticatedEmail)
      onAuthenticated(token, role, authenticatedEmail)
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : 'Connexion impossible.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="login-page">
      <section className="login-card">
        <span className="login-eyebrow">LOGPULSE</span>
        <h1>Connexion</h1>
        <p>Accédez à votre espace de monitoring.</p>
        <form onSubmit={handleSubmit}>
          <label>
            Adresse e-mail
            <input
              autoComplete="email"
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
            />
          </label>
          <label>
            Mot de passe
            <input
              autoComplete="current-password"
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
            />
          </label>
          {error && <p className="login-error" role="alert">{error}</p>}
          <button type="submit" disabled={submitting}>
            {submitting ? 'Connexion...' : 'Se connecter'}
          </button>
        </form>
      </section>
    </main>
  )
}
