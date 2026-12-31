import { useEffect, useState } from 'react'
import { apiUrl, authFetch, getApiError } from '../../../services/api'
import { Icon } from '../../components/Icon'
import './popup.css'

interface PreviewLineFile {
  id: string
  filename: string
  format: string
  total_logs: number
  preview_count: number
  has_more: boolean
  lines: unknown[]
}

interface PopupProps {
  fileId: string
  filename: string
  format: string
  status: string
  importDate: string
  size: number
  onClose: () => void
}

function formatCell(value: unknown): string {
  if (value === null || value === undefined || value === '') return '—'
  if (typeof value === 'object') {
    try {
      return JSON.stringify(value)
    } catch {
      return String(value)
    }
  }
  return String(value)
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function valueForKey(record: Record<string, unknown>, key: string): unknown {
  if (key in record) return record[key]
  if (key === '@timestamp') return record.timestamp
  if (key === 'timestamp') return record['@timestamp']
  return undefined
}

function tableColumns(lines: unknown[]): { key: string; label: string }[] {
  if (!lines.every(isRecord)) return []
  const keys = Array.from(new Set(lines.flatMap((line) => Object.keys(line))))
  const timestamp = keys.includes('@timestamp')
    ? '@timestamp'
    : keys.includes('timestamp')
      ? 'timestamp'
      : null
  const code = ['code', 'status_code', 'http_status'].find((key) => keys.includes(key)) ?? null
  const preferred = [
    timestamp,
    keys.includes('level') ? 'level' : null,
    keys.includes('service') ? 'service' : null,
    keys.includes('message') ? 'message' : null,
    code,
  ].filter((key): key is string => key !== null)
  const selected = preferred.length > 0 ? preferred : keys.slice(0, 5)
  return selected.map((key) => ({
    key,
    label: key === '@timestamp' || key === 'timestamp'
      ? 'TIMESTAMP'
      : key.toUpperCase(),
  }))
}

function statusLabel(status: string): string {
  if (status === 'completed') return 'INDEXED'
  if (status === 'processing') return 'PROCESSING'
  if (status === 'waiting') return 'WAITING'
  return 'FAILED'
}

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

export function Popup({ fileId, filename, format, status, importDate, size, onClose }: PopupProps) {
  const [preview, setPreview] = useState<PreviewLineFile | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const controller = new AbortController()

    const loadPreview = async () => {
      setLoading(true)
      setError(null)
      try {
        const response = await authFetch(
          apiUrl(`/api/v1/files/${encodeURIComponent(fileId)}/preview`),
          { signal: controller.signal },
        )
        if (!response.ok) throw new Error(await getApiError(response))
        setPreview(await response.json() as PreviewLineFile)
      } catch (loadError) {
        if (controller.signal.aborted) return
        setError(loadError instanceof Error ? loadError.message : 'Aperçu indisponible.')
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }

    void loadPreview()
    return () => controller.abort()
  }, [fileId])

  useEffect(() => {
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', closeOnEscape)
    return () => window.removeEventListener('keydown', closeOnEscape)
  }, [onClose])

  return (
    <div
      className="preview-backdrop"
      role="presentation"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose()
      }}
    >
      <section
        className="preview-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="preview-title"
      >
        <header className="preview-header">
          <div className="preview-title-row">
            <span className="preview-file-icon"><Icon name="logs" size={18} /></span>
            <div>
              <h2 id="preview-title">{filename}</h2>
              <p>
                Premières {preview?.preview_count ?? 10} lignes sur {preview?.total_logs ?? '—'} logs
              </p>
            </div>
          </div>
          <button type="button" className="preview-close" onClick={onClose} aria-label="Fermer">
            <Icon name="close" size={20} />
          </button>
        </header>

        <div className="preview-meta">
          <span>UPLOADED <b>{formatDate(importDate)}</b></span>
          <span>FILESIZE <b>{formatSize(size)}</b></span>
          <span>STATUS <b className="preview-status">{statusLabel(status)}</b></span>
          <span>FORMAT <b>{format.toUpperCase()}</b></span>
        </div>

        {loading && <div className="preview-state">Chargement des premières lignes...</div>}
        {error && <div className="preview-error">{error}</div>}
        {!loading && !error && preview && (
          <>
            <div className="preview-table-wrap">
              {preview.lines.every(isRecord) ? (
                <table className="preview-table">
                  <thead>
                    <tr>
                      <th>#</th>
                      {tableColumns(preview.lines).map((column) => (
                        <th key={column.key}>{column.label}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {preview.lines.map((line, index) => (
                      <tr key={index}>
                        <td className="preview-row-number">{index + 1}</td>
                        {tableColumns(preview.lines).map((column) => {
                          const value = isRecord(line) ? valueForKey(line, column.key) : undefined
                          const isLevel = column.key === 'level'
                          const isCode = ['code', 'status_code', 'http_status'].includes(column.key)
                          return (
                            <td key={column.key}>
                              {isLevel ? (
                                <span className={`preview-level preview-level-${formatCell(value).toLowerCase()}`}>
                                  {formatCell(value)}
                                </span>
                              ) : isCode ? (
                                <span className="preview-code">{formatCell(value)}</span>
                              ) : (
                                formatCell(value)
                              )}
                            </td>
                          )
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : (
                <table className="preview-table preview-text-table">
                  <thead>
                    <tr>
                      <th>#</th>
                      <th>Contenu</th>
                    </tr>
                  </thead>
                  <tbody>
                    {preview.lines.map((line, index) => (
                      <tr key={index}>
                        <td className="preview-row-number">{index + 1}</td>
                        <td>{formatCell(line)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          </>
        )}
      </section>
    </div>
  )
}