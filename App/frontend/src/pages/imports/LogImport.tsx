import { useRef, useState, type DragEvent } from 'react'
import { apiUrl, authFetch, getApiError } from '../../services/api'
import { Icon } from '../components/Icon'
import './LogImport.css'

const ALLOWED_EXTENSIONS = ['.csv', '.json', '.txt']
const MAX_SIZE = 200 * 1024 * 1024

type ImportStatus = 'ready' | 'uploading' | 'streaming' | 'completed' | 'error'

interface ImportItem {
  file: File
  status: ImportStatus
  message?: string
}

function fileExtension(filename: string): string {
  const dot = filename.lastIndexOf('.')
  return dot >= 0 ? filename.slice(dot).toLowerCase() : ''
}

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} o`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} Ko`
  return `${(bytes / 1024 / 1024).toFixed(1)} Mo`
}

export function LogImport() {
  const inputRef = useRef<HTMLInputElement>(null)
  const [items, setItems] = useState<ImportItem[]>([])
  const [dragging, setDragging] = useState(false)
  const [globalError, setGlobalError] = useState<string | null>(null)
  const importing = items.some(
    (item) => item.status === 'uploading' || item.status === 'streaming',
  )

  const addFiles = (files: File[]) => {
    setGlobalError(null)
    const supported = files.filter((file) =>
      ALLOWED_EXTENSIONS.includes(fileExtension(file.name)),
    )
    const rejected = files.length - supported.length
    const oversized = supported.filter((file) => file.size > MAX_SIZE)
    const accepted = supported.filter((file) => file.size <= MAX_SIZE)

    if (rejected > 0) {
      setGlobalError(
        `${rejected} fichier(s) ignoré(s) : seuls les fichiers .csv, .json et .txt sont acceptés.`,
      )
    } else if (oversized.length > 0) {
      setGlobalError(
        `${oversized.length} fichier(s) dépassent la taille maximale de 200 Mo.`,
      )
    }

    setItems((current) => [
      ...current,
      ...accepted
        .filter(
          (file) =>
            !current.some(
              (item) => item.file.name === file.name && item.file.size === file.size,
            ),
        )
        .map((file) => ({ file, status: 'ready' as const })),
    ])
  }

  const handleDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault()
    setDragging(false)
    addFiles(Array.from(event.dataTransfer.files))
  }

  const updateItem = (index: number, update: Partial<ImportItem>) => {
    setItems((current) =>
      current.map((item, itemIndex) =>
        itemIndex === index ? { ...item, ...update } : item,
      ),
    )
  }

  const importFiles = async () => {
    setGlobalError(null)
    for (let index = 0; index < items.length; index += 1) {
      const item = items[index]
      if (item.status === 'completed') continue

      const form = new FormData()
      form.append('file', item.file)

      try {
        updateItem(index, { status: 'uploading', message: 'Téléversement...' })
        const uploadResponse = await authFetch(apiUrl('/api/v1/files/'), {
          method: 'POST',
          body: form,
        })
        if (!uploadResponse.ok) {
          throw new Error(await getApiError(uploadResponse))
        }
        const upload = await uploadResponse.json() as { id?: string }
        if (!upload.id) throw new Error("L’API n’a pas retourné l’identifiant du fichier.")

        updateItem(index, { status: 'streaming', message: 'Envoi vers Logstash...' })
        const streamResponse = await authFetch(
          apiUrl(`/api/v1/files/${upload.id}/stream`),
          { method: 'POST' },
        )
        if (!streamResponse.ok) {
          throw new Error(await getApiError(streamResponse))
        }
        const stream = await streamResponse.json() as { streamed?: number }
        updateItem(index, {
          status: 'completed',
          message: `${stream.streamed ?? 'Tous les'} logs envoyés`,
        })
      } catch (error) {
        const message = error instanceof Error ? error.message : 'Import impossible.'
        updateItem(index, { status: 'error', message })
      }
    }
  }

  return (
    <main className="log-import-page">
      <section className="log-import-card">
        <div
          className={`drop-zone ${dragging ? 'is-dragging' : ''}`}
          onDragEnter={(event) => {
            event.preventDefault()
            setDragging(true)
          }}
          onDragOver={(event) => event.preventDefault()}
          onDragLeave={(event) => {
            event.preventDefault()
            if (event.currentTarget === event.target) setDragging(false)
          }}
          onDrop={handleDrop}
        >
          <input
            ref={inputRef}
            type="file"
            multiple
            accept=".csv,.json,.txt"
            onChange={(event) => addFiles(Array.from(event.target.files ?? []))}
          />
          <div className="drop-icon">
            <Icon name="upload" size={28} />
          </div>
          <h2>Déposez vos fichiers de logs ici</h2>
          <p>Glissez-déposez vos fichiers ou parcourez votre ordinateur</p>
          <button type="button" onClick={() => inputRef.current?.click()}>
            Choisir des fichiers
          </button>
          <span className="drop-formats">CSV, JSON ou TXT — 100 Mo maximum par fichier</span>
        </div>

        {globalError && <div className="import-alert">{globalError}</div>}

        {items.length > 0 && (
          <div className="import-queue">
            <div className="queue-heading">
              <h3>Fichiers sélectionnés ({items.length})</h3>
              <button
                type="button"
                className="clear-button"
                disabled={importing}
                onClick={() => setItems([])}
              >
                Tout retirer
              </button>
            </div>
            <div className="file-list">
              {items.map((item, index) => (
                <div className="file-row" key={`${item.file.name}-${item.file.size}-${index}`}>
                  <div className="file-kind">{fileExtension(item.file.name).slice(1).toUpperCase()}</div>
                  <div className="file-details">
                    <strong>{item.file.name}</strong>
                    <span>{formatSize(item.file.size)}</span>
                    {item.message && <small className={`status-${item.status}`}>{item.message}</small>}
                  </div>
                  {item.status !== 'completed' && item.status !== 'uploading' && item.status !== 'streaming' && (
                    <button
                      type="button"
                      className="remove-file"
                      aria-label={`Retirer ${item.file.name}`}
                      onClick={() => setItems((current) => current.filter((_, i) => i !== index))}
                    >
                      <Icon name="close" size={17} />
                    </button>
                  )}
                </div>
              ))}
            </div>
            <button
              type="button"
              className="import-button"
              disabled={importing || items.every((item) => item.status === 'completed')}
              onClick={importFiles}
            >
              <Icon name="upload" size={18} />
              {importing ? 'Import en cours...' : 'Importer les fichiers'}
            </button>
          </div>
        )}
      </section>
    </main>
  )
}
