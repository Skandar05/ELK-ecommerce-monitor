import { useEffect, useState } from 'react'
import { apiUrl, authFetch, getApiError } from '../../services/api'
import { Icon } from '../components/Icon'
import type { SearchCriteria } from '../logSearch/LogSearch'
import './SearchHistory.css'

const PAGE_SIZE = 25

interface SearchHistoryRecord {
  id: string
  query: string
  filters: Record<string, unknown>
  total_logs: number
  performed_at: string
}

interface SearchHistoryResponse {
  total: number
  page: number
  size: number
  pages: number
  results: SearchHistoryRecord[]
}

interface SearchHistoryProps {
  onRerun: (criteria: SearchCriteria) => void
}

function formatDate(value: string): string {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return new Intl.DateTimeFormat('fr-FR', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date)
}

function formatCount(value: number): string {
  return new Intl.NumberFormat('fr-FR').format(value)
}

function toDateTimeLocal(value: unknown): string {
  if (typeof value !== 'string' || !value) return ''
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  const local = new Date(date.getTime() - date.getTimezoneOffset() * 60_000)
  return local.toISOString().slice(0, 16)
}

function criteriaFromRecord(record: SearchHistoryRecord): SearchCriteria {
  const filters = record.filters
  const text = (value: unknown) => typeof value === 'string' ? value : ''

  return {
    q: record.query,
    service: text(filters.service),
    level: text(filters.level),
    eventType: text(filters.event_type),
    status: text(filters.status),
    httpStatus: text(filters.http_status),
    from: toDateTimeLocal(filters.start),
    to: toDateTimeLocal(filters.end),
    historyId: record.id,
    extraFilters: filters,
  }
}

export function SearchHistory({ onRerun }: SearchHistoryProps) {
  const [data, setData] = useState<SearchHistoryResponse | null>(null)
  const [query, setQuery] = useState('')
  const [page, setPage] = useState(1)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [deleting, setDeleting] = useState<string | null>(null)

  useEffect(() => {
    const controller = new AbortController()

    const load = async () => {
      setLoading(true)
      setError(null)
      const parameters = new URLSearchParams({
        page: String(page),
        size: String(PAGE_SIZE),
      })
      if (query.trim()) parameters.set('q', query.trim())

      try {
        const response = await authFetch(
          apiUrl(`/api/v1/logs/search/history?${parameters.toString()}`),
          { signal: controller.signal },
        )
        if (!response.ok) throw new Error(await getApiError(response))
        setData(await response.json() as SearchHistoryResponse)
      } catch (loadError) {
        if (controller.signal.aborted) return
        setError(
          loadError instanceof Error
            ? loadError.message
            : 'Chargement impossible.',
        )
        setData(null)
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }

    void load()
    return () => controller.abort()
  }, [page, query])

  const deleteEntry = async (record: SearchHistoryRecord) => {
    setDeleting(record.id)
    setError(null)
    try {
      const response = await authFetch(
        apiUrl(`/api/v1/logs/search/history/${record.id}`),
        { method: 'DELETE' },
      )
      if (!response.ok) throw new Error(await getApiError(response))
      setData((current) => current ? {
        ...current,
        total: Math.max(0, current.total - 1),
        results: current.results.filter((item) => item.id !== record.id),
      } : current)
    } catch (deleteError) {
      setError(
        deleteError instanceof Error
          ? deleteError.message
          : 'Suppression impossible.',
      )
    } finally {
      setDeleting(null)
    }
  }

  const filterEntries = (record: SearchHistoryRecord) => (
    Object.entries(record.filters)
      .filter(([, value]) => value !== null && value !== '')
  )

  return (
    <main className="search-history-page">
      <section className="search-history-card">
        <div className="search-history-toolbar">
          <label className="search-history-query">
            <Icon name="search" size={18} />
            <input
              value={query}
              onChange={(event) => {
                setQuery(event.target.value)
                setPage(1)
              }}
              placeholder="Rechercher dans l’historique..."
            />
          </label>
          <p>Les recherches sont enregistrées sans les résultats de logs.</p>
        </div>

        {error && <div className="search-history-error" role="alert">{error}</div>}

        <div className="search-history-table-wrap">
          <table className="search-history-table">
            <thead>
              <tr>
                <th>Recherche</th>
                <th>Filtres</th>
                <th>Résultats</th>
                <th>Effectuée le</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={5} className="search-history-empty">Chargement...</td>
                </tr>
              ) : data?.results.length ? (
                data.results.map((record) => (
                  <tr
                    key={record.id}
                    className="history-row-clickable"
                    onClick={() => onRerun(criteriaFromRecord(record))}
                    onKeyDown={(event) => {
                      if (event.key === 'Enter' || event.key === ' ') {
                        event.preventDefault()
                        onRerun(criteriaFromRecord(record))
                      }
                    }}
                    tabIndex={0}
                  >
                    <td>
                      <strong className="history-query">
                        {record.query || 'Tous les événements'}
                      </strong>
                    </td>
                    <td>
                      {filterEntries(record).length ? (
                        <div className="history-filter-list">
                          {filterEntries(record).map(([name, value]) => (
                            <span key={name}>
                              {name.replaceAll('_', ' ')} : {String(value)}
                            </span>
                          ))}
                        </div>
                      ) : (
                        <span className="history-no-filter">Aucun filtre</span>
                      )}
                    </td>
                    <td>{formatCount(record.total_logs)} logs</td>
                    <td>{formatDate(record.performed_at)}</td>
                    <td>
                      <button
                        type="button"
                        className="history-delete"
                        disabled={deleting === record.id}
                        onClick={(event) => {
                          event.stopPropagation()
                          void deleteEntry(record)
                        }}
                        aria-label="Supprimer cette recherche"
                      >
                        <Icon name="close" size={15} />
                      </button>
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan={5} className="search-history-empty">
                    Aucune recherche enregistrée.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        {data && (
          <div className="search-history-pagination">
            <span>{formatCount(data.total)} recherche{data.total > 1 ? 's' : ''}</span>
            <div>
              <button
                type="button"
                disabled={page <= 1}
                onClick={() => setPage((value) => value - 1)}
              >
                Précédent
              </button>
              <span>Page {data.page} / {Math.max(data.pages, 1)}</span>
              <button
                type="button"
                disabled={page >= data.pages}
                onClick={() => setPage((value) => value + 1)}
              >
                Suivant
              </button>
            </div>
          </div>
        )}
      </section>
    </main>
  )
}
