import { useEffect, useState } from 'react'
import { apiUrl, authFetch, getApiError } from '../../services/api'
import { Icon } from '../components/Icon'
import { Popup } from './popup/popup'
import './ImportHistory.css'

interface ImportRecord {
  id: string
  filename: string
  format: 'csv' | 'json' | 'txt'
  importDate: string
  taille: number
  NbLog: number
  status: 'waiting' | 'processing' | 'completed' | 'failed'
}

interface ImportHistoryResponse {
  total: number
  page: number
  size: number
  pages: number
  results: ImportRecord[]
}

const PAGE_SIZE = 10

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} o`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} Ko`
  return `${(bytes / 1024 / 1024).toFixed(1)} Mo`
}

function formatDate(value: string): string {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return new Intl.DateTimeFormat('fr-FR', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date)
}

export function ImportHistory() {
  const [data, setData] = useState<ImportHistoryResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [query, setQuery] = useState('')
  const [format, setFormat] = useState('')
  const [status, setStatus] = useState('')
  const [page, setPage] = useState(1)
  const [selectedFile, setSelectedFile] = useState<ImportRecord | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    const params = new URLSearchParams({
      page: String(page),
      size: String(PAGE_SIZE),
    })
    if (query) params.set('q', query)
    if (format) params.set('format', format)
    if (status) params.set('status', status)

    const load = async () => {
      setLoading(true)
      setError(null)
      try {
        const response = await authFetch(
          apiUrl(`/api/v1/files/history?${params.toString()}`),
          { signal: controller.signal },
        )
        if (!response.ok) throw new Error(await getApiError(response))
        setData(await response.json() as ImportHistoryResponse)
      } catch (loadError) {
        if (controller.signal.aborted) return
        setError(loadError instanceof Error ? loadError.message : 'Chargement impossible.')
        setData(null)
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }

    void load()
    return () => controller.abort()
  }, [format, page, query, status])

  return (
    <main className="history-page">
      <section className="history-card">
        <div className="history-toolbar">
          <label className="history-search">
            <Icon name="search" size={18} />
            <input
              value={query}
              onChange={(event) => {
                setQuery(event.target.value)
                setPage(1)
              }}
              placeholder="Rechercher un fichier..."
            />
          </label>
          <select
            value={format}
            onChange={(event) => {
              setFormat(event.target.value)
              setPage(1)
            }}
            aria-label="Filtrer par format"
          >
            <option value="">Tous les formats</option>
            <option value="csv">CSV</option>
            <option value="json">JSON</option>
            <option value="txt">TXT</option>
          </select>
          <select
            value={status}
            onChange={(event) => {
              setStatus(event.target.value)
              setPage(1)
            }}
            aria-label="Filtrer par statut"
          >
            <option value="">Tous les statuts</option>
            <option value="completed">Importé</option>
            <option value="processing">En cours</option>
            <option value="waiting">En attente</option>
            <option value="failed">Échec</option>
          </select>
        </div>

        {error && <div className="history-error">{error}</div>}

        <div className="history-table-wrap">
          <table className="history-table">
            <thead>
              <tr>
                <th>Fichier</th>
                <th>Format</th>
                <th>Logs</th>
                <th>Taille</th>
                <th>Statut</th>
                <th>Importé le</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={6} className="history-empty">Chargement...</td>
                </tr>
              ) : data?.results.length ? (
                data.results.map((record) => (
                  <tr
                    key={record.id}
                    className="history-row-clickable"
                    onClick={() => setSelectedFile(record)}
                    onKeyDown={(event) => {
                      if (event.key === 'Enter' || event.key === ' ') {
                        event.preventDefault()
                        setSelectedFile(record)
                      }
                    }}
                    tabIndex={0}
                  >
                    <td>
                      <div className="history-file">
                        <span className="history-file-icon">
                          <Icon name="logs" size={17} />
                        </span>
                        <strong title={record.filename}>{record.filename}</strong>
                      </div>
                    </td>
                    <td><span className="format-badge">{record.format.toUpperCase()}</span></td>
                    <td>{new Intl.NumberFormat('fr-FR').format(record.NbLog)}</td>
                    <td>{formatSize(record.taille)}</td>
                    <td>
                      <span className={`status-badge status-${record.status}`}>
                        {record.status === 'completed'
                          ? 'Importé'
                          : record.status === 'processing'
                            ? 'En cours'
                            : record.status === 'waiting'
                              ? 'En attente'
                              : 'Échec'}
                      </span>
                    </td>
                    <td>{formatDate(record.importDate)}</td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan={6} className="history-empty">
                    Aucun fichier trouvé.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        {data && (
          <div className="history-pagination">
            <span>
              {data.total} fichier{data.total > 1 ? 's' : ''}
            </span>
            <div>
              <button
                type="button"
                disabled={page <= 1}
                onClick={() => setPage((current) => current - 1)}
              >
                Précédent
              </button>
              <span>Page {data.page} / {Math.max(data.pages, 1)}</span>
              <button
                type="button"
                disabled={page >= data.pages}
                onClick={() => setPage((current) => current + 1)}
              >
                Suivant
              </button>
            </div>
          </div>
        )}
      </section>
      {selectedFile && (
        <Popup
          fileId={selectedFile.id}
          filename={selectedFile.filename}
          format={selectedFile.format}
          status={selectedFile.status}
          importDate={selectedFile.importDate}
          size={selectedFile.taille}
          onClose={() => setSelectedFile(null)}
        />
      )}
    </main>
  )
}
