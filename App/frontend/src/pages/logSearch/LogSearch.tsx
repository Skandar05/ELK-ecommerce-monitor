import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react'
import { apiUrl, authFetch, getApiError } from '../../services/api'
import { Icon } from '../components/Icon'
import './LogSearch.css'

const PAGE_SIZE = 10

export interface SearchCriteria {
  q: string
  service: string
  level: string
  eventType: string
  status: string
  httpStatus: string
  from: string
  to: string
  historyId?: string
  extraFilters?: Record<string, unknown>
}

interface SearchParameters extends SearchCriteria {
  page: number
}

interface LogResult {
  id: string
  index: string
  source: Record<string, unknown>
}

interface SearchResponse {
  total: number
  page: number
  size: number
  pages: number
  results: LogResult[]
}

const emptyCriteria: SearchCriteria = {
  q: '',
  service: '',
  level: '',
  eventType: '',
  status: '',
  httpStatus: '',
  from: '',
  to: '',
}

interface LogSearchProps {
  rerun?: {
    criteria: SearchCriteria
    requestId: number
  } | null
}

function toApiDate(value: string): string {
  return value ? new Date(value).toISOString() : ''
}

function buildSearchUrl(parameters: SearchParameters): string {
  const query = new URLSearchParams({
    page: String(parameters.page),
    size: String(PAGE_SIZE),
  })

  const textParameters: Array<[string, string]> = [
    ['q', parameters.q.trim()],
    ['service', parameters.service.trim()],
    ['level', parameters.level.trim()],
    ['event_type', parameters.eventType.trim()],
    ['status', parameters.status.trim()],
    ['from', toApiDate(parameters.from)],
    ['to', toApiDate(parameters.to)],
  ]

  for (const [name, value] of textParameters) {
    if (value) query.set(name, value)
  }

  if (parameters.httpStatus.trim()) {
    query.set('http_status', parameters.httpStatus.trim())
  }
  if (parameters.historyId) {
    query.set('history_id', parameters.historyId)
  }

  const handledFilters = new Set([
    'q',
    'page',
    'size',
    'service',
    'level',
    'event_type',
    'status',
    'http_status',
    'history_id',
    'start',
    'end',
  ])
  for (const [name, value] of Object.entries(parameters.extraFilters ?? {})) {
    if (
      handledFilters.has(name)
      || value === null
      || value === undefined
      || value === ''
    ) continue
    query.set(name, String(value))
  }

  return `${apiUrl('/api/v1/logs/search')}?${query.toString()}`
}

function sourceText(value: unknown): string {
  return typeof value === 'string' ? value : ''
}

function formatTimestamp(value: unknown): string {
  if (typeof value !== 'string') return 'Date inconnue'

  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value

  return new Intl.DateTimeFormat('fr-FR', {
    dateStyle: 'medium',
    timeStyle: 'medium',
  }).format(date)
}

function formatCount(value: number): string {
  return new Intl.NumberFormat('fr-FR').format(value)
}

interface LogSearchProps {
  initialCriteria?: SearchCriteria
  rerunRequest?: number
}

export function LogSearch({ initialCriteria, rerunRequest }: LogSearchProps) {
  const [criteria, setCriteria] = useState<SearchCriteria>(
    initialCriteria ?? emptyCriteria,
  )
  const [lastSearch, setLastSearch] = useState<SearchParameters | null>(null)
  const [response, setResponse] = useState<SearchResponse | null>(null)
  const [advancedOpen, setAdvancedOpen] = useState(false)
  const [hasSearched, setHasSearched] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const requestController = useRef<AbortController | null>(null)
  const requestId = useRef(0)

  const executeSearch = useCallback(async (parameters: SearchParameters) => {
    requestController.current?.abort()
    const controller = new AbortController()
    requestController.current = controller
    const currentRequestId = ++requestId.current

    setLastSearch(parameters)
    setHasSearched(true)
    setIsLoading(true)
    setError(null)

    try {
      const result = await authFetch(buildSearchUrl(parameters), {
        signal: controller.signal,
      })
      if (!result.ok) throw new Error(await getApiError(result))

      const data = await result.json() as SearchResponse
      if (requestId.current === currentRequestId) setResponse(data)
    } catch (requestError) {
      if (controller.signal.aborted) return
      setError(
        requestError instanceof Error
          ? requestError.message
          : 'La recherche a échoué.',
      )
      setResponse(null)
    } finally {
      if (requestId.current === currentRequestId) setIsLoading(false)
    }
  }, [])

  useEffect(() => () => requestController.current?.abort(), [])

  useEffect(() => {
    if (!initialCriteria || !rerunRequest) return
    const timer = window.setTimeout(() => {
      void executeSearch({ ...initialCriteria, page: 1 })
    }, 0)
    return () => window.clearTimeout(timer)
  }, [executeSearch, initialCriteria, rerunRequest])

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    void executeSearch({ ...criteria, page: 1 })
  }

  const handleClear = () => {
    requestController.current?.abort()
    requestId.current += 1
    setCriteria(emptyCriteria)
    setLastSearch(null)
    setResponse(null)
    setHasSearched(false)
    setIsLoading(false)
    setError(null)
  }

  const updateCriteria = (field: keyof SearchCriteria, value: string) => {
    setCriteria((current) => ({ ...current, [field]: value }))
  }

  const currentPage = response?.page ?? lastSearch?.page ?? 1
  const totalPages = response?.pages ?? 0

  return (
    <main className="log-search-page">
      <section className="log-search-panel">
        <div className="log-search-intro">
          <div>
            <span className="log-search-eyebrow">LOGPULSE · EXPLORATEUR</span>
            <h2>Retrouvez le bon signal</h2>
            <p>
              Recherchez dans vos logs avec des mots complets, des fragments ou
              une petite faute de frappe.
            </p>
          </div>
          <div className="search-capability">
            <span className="search-capability-dot" />
            Recherche intelligente
          </div>
        </div>

        <form className="log-search-form" onSubmit={handleSubmit}>
          <label className="log-search-input-wrap" htmlFor="log-search-query">
            <Icon name="search" size={21} />
            <input
              id="log-search-query"
              type="search"
              value={criteria.q}
              onChange={(event) => updateCriteria('q', event.target.value)}
              placeholder="Ex. api-gateway, datavase, paiement refusé…"
              autoComplete="off"
            />
            {criteria.q && (
              <button
                type="button"
                className="search-clear-query"
                aria-label="Effacer le texte recherché"
                onClick={() => updateCriteria('q', '')}
              >
                <Icon name="close" size={17} />
              </button>
            )}
          </label>
          <button className="log-search-submit" type="submit" disabled={isLoading}>
            <Icon name="search" size={17} />
            {isLoading ? 'Recherche…' : 'Rechercher'}
          </button>
        </form>

        <div className="log-search-hints">
          <span>Essayez</span>
          {['api-gateway', 'datavase', 'timeout database'].map((example) => (
            <button
              key={example}
              type="button"
              onClick={() => updateCriteria('q', example)}
            >
              {example}
            </button>
          ))}
          <span className="hint-description">Les fragments de 3 caractères ou plus sont pris en charge.</span>
        </div>

        <div className="search-filter-actions">
          <button
            type="button"
            className={`advanced-toggle ${advancedOpen ? 'is-open' : ''}`}
            aria-expanded={advancedOpen}
            aria-controls="log-search-filters"
            onClick={() => setAdvancedOpen((open) => !open)}
          >
            <span className="filter-glyph" aria-hidden="true">☷</span>
            Filtres avancés
            <span className="filter-chevron">{advancedOpen ? '−' : '+'}</span>
          </button>
          {(lastSearch || Object.values(criteria).some(Boolean)) && (
            <button type="button" className="reset-search" onClick={handleClear}>
              Effacer la recherche
            </button>
          )}
        </div>

        {advancedOpen && (
          <div className="log-search-filters" id="log-search-filters">
            <label>
              <span>Service</span>
              <input
                value={criteria.service}
                onChange={(event) => updateCriteria('service', event.target.value)}
                placeholder="ex. api-gateway"
              />
            </label>
            <label>
              <span>Niveau</span>
              <input
                value={criteria.level}
                onChange={(event) => updateCriteria('level', event.target.value)}
                placeholder="ex. ERROR"
              />
            </label>
            <label>
              <span>Type d’événement</span>
              <input
                value={criteria.eventType}
                onChange={(event) => updateCriteria('eventType', event.target.value)}
                placeholder="ex. payment_failed"
              />
            </label>
            <label>
              <span>Statut</span>
              <input
                value={criteria.status}
                onChange={(event) => updateCriteria('status', event.target.value)}
                placeholder="ex. failed"
              />
            </label>
            <label>
              <span>Code HTTP</span>
              <input
                type="number"
                min="100"
                max="599"
                value={criteria.httpStatus}
                onChange={(event) => updateCriteria('httpStatus', event.target.value)}
                placeholder="ex. 504"
              />
            </label>
            <label>
              <span>Depuis</span>
              <input
                type="datetime-local"
                value={criteria.from}
                onChange={(event) => updateCriteria('from', event.target.value)}
              />
            </label>
            <label>
              <span>Jusqu’à</span>
              <input
                type="datetime-local"
                value={criteria.to}
                onChange={(event) => updateCriteria('to', event.target.value)}
              />
            </label>
            <p className="filters-note">Les filtres sont combinés avec la recherche textuelle.</p>
          </div>
        )}

        {error && (
          <div className="log-search-error" role="alert">
            <Icon name="error" size={19} />
            <span>{error}</span>
            <button
              type="button"
              onClick={() => lastSearch && void executeSearch(lastSearch)}
            >
              Réessayer
            </button>
          </div>
        )}

        {hasSearched && !error && (
          <div className="search-results-heading" aria-live="polite">
            <div>
              <h3>Résultats</h3>
              {!isLoading && response && (
                <p>
                  {formatCount(response.total)} événement{response.total > 1 ? 's' : ''}
                  {lastSearch?.q.trim() && <> pour <strong>« {lastSearch.q.trim()} »</strong></>}
                </p>
              )}
            </div>
            {response && response.total > 0 && (
              <span className="results-page-count">
                Page {formatCount(currentPage)} sur {formatCount(totalPages)}
              </span>
            )}
          </div>
        )}

        {isLoading && (
          <div className="search-loading" role="status">
            <span className="search-spinner" />
            Recherche dans vos événements…
          </div>
        )}

        {hasSearched && !isLoading && !error && response?.total === 0 && (
          <div className="search-empty">
            <span className="search-empty-icon"><Icon name="search" size={23} /></span>
            <h3>Aucun résultat trouvé</h3>
            <p>Essayez un autre mot, une partie du terme ou retirez certains filtres.</p>
          </div>
        )}

        {response && response.results.length > 0 && !isLoading && (
          <>
            <div className="log-results-list">
              {response.results.map((item) => {
                const level = sourceText(item.source.level)
                const service = sourceText(item.source.service) || 'Service inconnu'
                const message = sourceText(item.source.message)
                const eventType = sourceText(item.source.event_type)

                return (
                  <article className="log-result-card" key={`${item.index}-${item.id}`}>
                    <div className="log-result-topline">
                      <div className="log-result-tags">
                        {level && (
                          <span className={`log-level-badge level-${level.toLowerCase()}`}>
                            {level}
                          </span>
                        )}
                        <span className="log-service-name">{service}</span>
                        {eventType && <span className="log-event-type">{eventType}</span>}
                      </div>
                      <time className="log-result-time">
                        {formatTimestamp(item.source['@timestamp'])}
                      </time>
                    </div>
                    <p className="log-result-message">
                      {message || eventType || 'Aucun message pour cet événement.'}
                    </p>
                    <details className="log-result-details">
                      <summary>Voir les détails</summary>
                      <pre>{JSON.stringify(item.source, null, 2)}</pre>
                    </details>
                  </article>
                )
              })}
            </div>

            {totalPages > 1 && (
              <nav className="log-search-pagination" aria-label="Pagination des résultats">
                <span>
                  {formatCount(response.total)} résultats · {PAGE_SIZE} par page
                </span>
                <div>
                  <button
                    type="button"
                    disabled={isLoading || currentPage <= 1}
                    onClick={() => lastSearch && void executeSearch({
                      ...lastSearch,
                      page: currentPage - 1,
                    })}
                  >
                    Précédent
                  </button>
                  <span>{formatCount(currentPage)} / {formatCount(totalPages)}</span>
                  <button
                    type="button"
                    disabled={isLoading || currentPage >= totalPages}
                    onClick={() => lastSearch && void executeSearch({
                      ...lastSearch,
                      page: currentPage + 1,
                    })}
                  >
                    Suivant
                  </button>
                </div>
              </nav>
            )}
          </>
        )}

        {!hasSearched && (
          <div className="search-welcome">
            <span className="search-welcome-icon"><Icon name="logs" size={22} /></span>
            <div>
              <h3>Votre recherche commence ici</h3>
              <p>
                Saisissez un mot ou une expression, puis lancez la recherche.
                Les résultats les plus pertinents apparaîtront en premier.
              </p>
            </div>
          </div>
        )}
      </section>
    </main>
  )
}
