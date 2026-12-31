import { useEffect, useState } from 'react'
import { apiUrl } from '../../services/api'
import { Icon, type IconName } from './Icon'

export type PageId =
  | 'overview'
  | 'imports'
  | 'importHistory'
  | 'logSearch'
  | 'searchHistory'
  | 'kibana'
  | 'administration'

interface SidebarProps {
  activePage: PageId
  isOpen: boolean
  onNavigate: (page: PageId) => void
  onClose: () => void
  role: string | null
}

const navigation: { id: PageId; label: string; icon: IconName }[] = [
  { id: 'overview', label: "Vue d'ensemble", icon: 'grid' },
  { id: 'imports', label: 'Importer des logs', icon: 'upload' },
  { id: 'importHistory', label: 'Historique des imports', icon: 'history' },
  { id: 'logSearch', label: 'Recherche des logs', icon: 'search' },
  { id: 'searchHistory', label: 'Historique des recherches', icon: 'clock' },
  { id: 'kibana', label: 'Analyse Kibana', icon: 'chart' },
  { id: 'administration', label: 'Administration', icon: 'settings' },
]

type ServiceHealth = 'checking' | 'healthy' | 'unhealthy'

interface HealthResponse {
  mongo?: string
  elasticsearch?: string
  redis?: string
}

export function Sidebar({
  activePage,
  isOpen,
  onNavigate,
  onClose,
  role,
}: SidebarProps) {
  const [health, setHealth] = useState<ServiceHealth>('checking')
  const [checkedAt, setCheckedAt] = useState<Date | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    let active = true

    const checkHealth = async () => {
      try {
        const response = await fetch(apiUrl('/api/health'), {
          signal: controller.signal,
          cache: 'no-store',
        })
        if (!response.ok) {
          throw new Error(`Health check returned ${response.status}`)
        }

        const result = await response.json() as HealthResponse
        const services: (keyof HealthResponse)[] = [
          'mongo',
          'elasticsearch',
          'redis',
        ]
        const allHealthy = services.every((service) => result[service] === 'healthy')
        if (active) {
          setHealth(allHealthy ? 'healthy' : 'unhealthy')
          setCheckedAt(new Date())
        }
      } catch {
        if (active && !controller.signal.aborted) {
          setHealth('unhealthy')
          setCheckedAt(new Date())
        }
      }
    }

    void checkHealth()
    const intervalId = window.setInterval(checkHealth, 60_000)
    return () => {
      active = false
      controller.abort()
      window.clearInterval(intervalId)
    }
  }, [])

  const updatedLabel = checkedAt
    ? `Vérifié à ${new Intl.DateTimeFormat('fr-FR', {
      hour: '2-digit',
      minute: '2-digit',
    }).format(checkedAt)}`
    : 'Vérification en cours'

  return (
    <>
      <button
        className={`sidebar-scrim ${isOpen ? 'is-visible' : ''}`}
        type="button"
        aria-label="Fermer le menu"
        onClick={onClose}
      />
      <aside className={`sidebar ${isOpen ? 'is-open' : ''}`}>
        <div className="brand">
          <div className="brand-mark">
            <Icon name="bars" size={27} strokeWidth={2.2} />
          </div>
          <div className="brand-copy">
            <span className="brand-name">LOGPULSE</span>
            <span className="brand-tagline">COMMERCE MONITOR</span>
          </div>
        </div>

        <div className="sidebar-content">
          <div>
            <p className="sidebar-label">Espace de travail</p>
            <nav className="sidebar-nav" aria-label="Navigation principale">
              {navigation
                .filter((item) => role === 'admin' || !['imports', 'importHistory', 'administration'].includes(item.id))
                .map((item) => (
                <button
                  aria-current={activePage === item.id ? 'page' : undefined}
                  className={`sidebar-link ${activePage === item.id ? 'is-active' : ''}`}
                  key={item.id}
                  onClick={() => onNavigate(item.id)}
                  type="button"
                >
                  <Icon name={item.icon} size={19} />
                  <span>{item.label}</span>
                </button>
                ))}
            </nav>
          </div>

          <div className="sidebar-status">
            <p className="sidebar-label">État du système</p>
            <div className="service-state" role="status" aria-live="polite">
              <span
                className={`service-dot ${
                  health === 'healthy'
                    ? 'is-healthy'
                    : health === 'unhealthy'
                      ? 'is-unhealthy'
                      : ''
                }`}
              />
              <span>
                {health === 'healthy'
                  ? 'Tous les services opérationnels'
                  : health === 'unhealthy'
                    ? 'Services indisponibles'
                    : 'Vérification des services'}
              </span>
            </div>
            <p className="service-updated">{updatedLabel}</p>
          </div>
        </div>
      </aside>
    </>
  )
}
