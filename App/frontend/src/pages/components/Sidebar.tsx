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

export function Sidebar({
  activePage,
  isOpen,
  onNavigate,
  onClose,
  role,
}: SidebarProps) {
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
                .filter((item) => item.id !== 'administration')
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

          {role === 'admin' && (
            <div>
              <p className="sidebar-label">Espace admin</p>
              <nav className="sidebar-nav" aria-label="Navigation administration">
                <button
                  aria-current={activePage === 'overview' ? 'page' : undefined}
                  className={`sidebar-link ${activePage === 'overview' ? 'is-active' : ''}`}
                  onClick={() => onNavigate('overview')}
                  type="button"
                >
                  <Icon name="chart" size={19} />
                  <span>Monitoring</span>
                </button>
                <button
                  aria-current={activePage === 'administration' ? 'page' : undefined}
                  className={`sidebar-link ${activePage === 'administration' ? 'is-active' : ''}`}
                  onClick={() => onNavigate('administration')}
                  type="button"
                >
                  <Icon name="settings" size={19} />
                  <span>Administration</span>
                </button>
              </nav>
            </div>
          )}

        </div>
      </aside>
    </>
  )
}
