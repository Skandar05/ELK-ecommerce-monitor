import { useState } from 'react'
import './App.css'
import { clearAuth, getAuthEmail, getAuthRole, getAuthToken } from './services/api'
import { Sidebar, type PageId } from './pages/components/Sidebar'
import { TopBar } from './pages/components/TopBar'
import { Dashboard } from './pages/dashboard/Dashboard'
import { LogImport } from './pages/imports/LogImport'
import { ImportHistory } from './pages/importHistory/ImportHistory'
import { LogSearch, type SearchCriteria } from './pages/logSearch/LogSearch'
import { SearchHistory } from './pages/searchHistory/SearchHistory'
import KibanaDashboard from './pages/Kibana/KibanaDashboard'
import { Login } from './pages/components/Login'

const pageTitles: Record<PageId, { title: string; subtitle: string }> = {
  overview: {
    title: "Vue d'ensemble",
    subtitle: 'Suivez la santé de votre plateforme en temps réel',
  },
  imports: {
    title: 'Importer des logs',
    subtitle: 'Envoyez des fichiers de logs vers votre plateforme',
  },
  importHistory: {
    title: 'Historique des imports',
    subtitle: 'Consultez les fichiers de logs précédemment importés',
  },
  logSearch: {
    title: 'Recherche des logs',
    subtitle: 'Explorez et filtrez les événements de votre plateforme',
  },
  searchHistory: {
    title: 'Historique des recherches',
    subtitle: 'Retrouvez vos recherches récentes',
  },
  kibana: {
    title: 'Analyse Kibana',
    subtitle: 'Accédez aux outils avancés d’analyse',
  },
  administration: {
    title: 'Administration',
    subtitle: 'Gérez les paramètres de la plateforme',
  },
}

function App() {
  const [token, setToken] = useState(getAuthToken)
  const [role, setRole] = useState(getAuthRole)
  const [email, setEmail] = useState(getAuthEmail)
  const [activePage, setActivePage] = useState<PageId>('overview')
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [rerunCriteria, setRerunCriteria] = useState<SearchCriteria | null>(null)
  const [rerunRequest, setRerunRequest] = useState(0)
  const page = pageTitles[activePage]

  if (!token) {
    return (
      <Login
        onAuthenticated={(nextToken, nextRole, nextEmail) => {
          setToken(nextToken)
          setRole(nextRole)
          setEmail(nextEmail)
        }}
      />
    )
  }

  return (
    <div className="app-shell">
      <Sidebar
        activePage={activePage}
        isOpen={sidebarOpen}
        role={role}
        onNavigate={(nextPage) => {
          setActivePage(nextPage)
          setSidebarOpen(false)
        }}
        onClose={() => setSidebarOpen(false)}
      />
      <div className="app-main">
        <TopBar
          title={page.title}
          subtitle={page.subtitle}
          onMenuClick={() => setSidebarOpen(true)}
          email={email}
          role={role}
          onLogout={() => {
            clearAuth()
            setToken(null)
            setRole(null)
            setEmail(null)
          }}
        />
        {activePage === 'overview' ? (
          <Dashboard onNavigate={() => setActivePage('logSearch')} />
        ) : activePage === 'imports' ? (
          <LogImport />
        ) : activePage === 'importHistory' ? (
          <ImportHistory />
        ) : activePage === 'logSearch' ? (
          <LogSearch
            key={rerunRequest}
            initialCriteria={rerunCriteria ?? undefined}
            rerunRequest={rerunRequest}
          />
        ) : activePage === 'searchHistory' ? (
          <SearchHistory onRerun={(criteria) => {
            setRerunCriteria(criteria)
            setRerunRequest((request) => request + 1)
            setActivePage('logSearch')
          }} />
        ) : activePage === 'kibana' ? (
          <KibanaDashboard />
        ) : (
          <main className="placeholder-page">
            <section className="placeholder-card">
              <span className="placeholder-eyebrow">LOGPULSE</span>
              <h2>{page.title}</h2>
              <p>Cette section sera disponible prochainement.</p>
            </section>
          </main>
        )}
      </div>
    </div>
  )
}

export default App
