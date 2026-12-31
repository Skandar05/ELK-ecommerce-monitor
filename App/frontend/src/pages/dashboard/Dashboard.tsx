import { useEffect, useMemo, useState } from 'react'
import { apiUrl, authFetch, getApiError } from '../../services/api'
import { Icon, type IconName } from '../components/Icon'
import './Dashboard.css'
import type {
  DashboardBucket,
  DashboardPeriod,
  DashboardStats,
  DashboardTimelinePoint,
} from './dashboardTypes'

const periods: { value: DashboardPeriod; label: string }[] = [
  { value: 'all', label: 'Toutes les périodes' },
  { value: 'today', label: "Aujourd'hui" },
  { value: '7d', label: '7 jours' },
  { value: '30d', label: '30 jours' },
  { value: 'custom', label: 'Personnalisé' },
]

const levelColors: Record<string, string> = {
  INFO: '#2d6cf0',
  WARN: '#f6a20a',
  WARNING: '#f6a20a',
  ERROR: '#f0444c',
  DEBUG: '#96a6be',
  TRACE: '#a78bfa',
}

const metricCards: {
  key: 'total_logs' | 'transactions' | 'errors' | 'suspicious'
  label: string
  icon: IconName
  tone: 'blue' | 'purple' | 'red' | 'amber'
  comparisonKey:
    | 'total_logs_percent'
    | 'transactions_percent'
    | 'errors_percent'
    | 'suspicious_percent'
  positiveIsGood: boolean
}[] = [
  {
    key: 'total_logs',
    label: 'Total des logs',
    icon: 'logs',
    tone: 'blue',
    comparisonKey: 'total_logs_percent',
    positiveIsGood: true,
  },
  {
    key: 'transactions',
    label: 'Transactions',
    icon: 'activity',
    tone: 'purple',
    comparisonKey: 'transactions_percent',
    positiveIsGood: true,
  },
  {
    key: 'errors',
    label: 'Erreurs',
    icon: 'error',
    tone: 'red',
    comparisonKey: 'errors_percent',
    positiveIsGood: false,
  },
  {
    key: 'suspicious',
    label: 'Événements suspects',
    icon: 'alert',
    tone: 'amber',
    comparisonKey: 'suspicious_percent',
    positiveIsGood: false,
  },
]

function localDateTimeValue(date: Date): string {
  const offset = date.getTimezoneOffset() * 60_000
  return new Date(date.getTime() - offset).toISOString().slice(0, 16)
}

function compactNumber(value: number): string {
  return new Intl.NumberFormat('fr-FR', {
    notation: 'compact',
    maximumFractionDigits: 2,
  }).format(value)
}

function fullNumber(value: number): string {
  return new Intl.NumberFormat('fr-FR', {
    maximumFractionDigits: 0,
  }).format(value)
}

function percentage(value: number | null, digits = 1): string {
  if (value === null || !Number.isFinite(value)) return '—'
  return `${new Intl.NumberFormat('fr-FR', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(value)} %`
}

function changeLabel(value: number | null): string {
  if (value === null || !Number.isFinite(value)) return 'Aucune comparaison'
  const sign = value > 0 ? '+' : ''
  return `${sign}${new Intl.NumberFormat('fr-FR', {
    maximumFractionDigits: 1,
  }).format(value)} %`
}

function rangeLabel(value: number | null): string {
  if (value === null || !Number.isFinite(value)) return '—'
  const sign = value > 0 ? '+' : ''
  return `${sign}${new Intl.NumberFormat('fr-FR', {
    maximumFractionDigits: 2,
  }).format(value)} pt`
}

function useDashboardStats(
  period: DashboardPeriod,
  customStart: string,
  customEnd: string,
  refreshKey: number,
) {
  const [stats, setStats] = useState<DashboardStats | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [updatedAt, setUpdatedAt] = useState<Date | null>(null)

  useEffect(() => {
    if (period === 'custom' && (!customStart || !customEnd)) {
      return
    }

    const controller = new AbortController()
    const query = new URLSearchParams()
    if (period !== 'all') {
      query.set('period', period)
    }
    if (period === 'custom') {
      query.set('from', new Date(customStart).toISOString())
      query.set('to', new Date(customEnd).toISOString())
    }

    const loadStats = async () => {
      setLoading(true)
      setError(null)
      try {
        const response = await authFetch(
          apiUrl(`/api/v1/logs/stats?${query.toString()}`),
          { signal: controller.signal },
        )
        if (!response.ok) {
          throw new Error(await getApiError(response))
        }
        const result = await response.json() as DashboardStats
        setStats(result)
        setUpdatedAt(new Date())
      } catch (requestError) {
        if (controller.signal.aborted) return
        setStats(null)
        setError(
          requestError instanceof Error
            ? requestError.message
            : 'Impossible de charger les statistiques.',
        )
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }

    void loadStats()
    return () => controller.abort()
  }, [period, customStart, customEnd, refreshKey])

  const waitingForRange = period === 'custom' && (!customStart || !customEnd)
  return {
    stats: waitingForRange ? null : stats,
    error: waitingForRange ? null : error,
    loading: waitingForRange ? false : loading,
    updatedAt,
  }
}

function MetricCard({
  label,
  value,
  icon,
  tone,
  comparison,
  positiveIsGood,
}: {
  label: string
  value: number | null
  icon: IconName
  tone: string
  comparison: number | null
  positiveIsGood: boolean
}) {
  const goodChange = comparison !== null
    && (comparison === 0 || (comparison > 0) === positiveIsGood)
  const changeClass = comparison === null
    ? 'neutral'
    : goodChange
      ? 'positive'
      : 'negative'

  return (
    <article className="metric-card">
      <div className={`metric-icon tone-${tone}`}>
        <Icon name={icon} size={21} />
      </div>
      <div className="metric-content">
        <p className="metric-label">{label}</p>
        <p className="metric-value">{value === null ? '—' : compactNumber(value)}</p>
        <p className={`metric-change ${changeClass}`}>
          <strong>{changeLabel(comparison)}</strong>
          <span>vs. période précédente</span>
        </p>
      </div>
    </article>
  )
}

function TimelineChart({
  points,
  interval,
}: {
  points: DashboardTimelinePoint[]
  interval: string
}) {
  const chart = useMemo(() => {
    if (points.length === 0) return null

    const width = 780
    const height = 250
    const left = 44
    const right = 8
    const top = 14
    const bottom = 32
    const values = points.map((point) => point.count)
    const maximum = Math.max(...values, 1)
    const plotWidth = width - left - right
    const plotHeight = height - top - bottom
    const coordinates = values.map((value, index) => ({
      x: left + (values.length === 1 ? plotWidth / 2 : (index / (values.length - 1)) * plotWidth),
      y: top + plotHeight - (value / maximum) * plotHeight,
    }))
    const line = coordinates
      .map((point, index) => `${index === 0 ? 'M' : 'L'} ${point.x} ${point.y}`)
      .join(' ')
    const area = `${line} L ${coordinates.at(-1)?.x ?? left} ${top + plotHeight} L ${left} ${top + plotHeight} Z`
    const labelIndexes = [...new Set([
      0,
      Math.round((points.length - 1) / 3),
      Math.round(((points.length - 1) * 2) / 3),
      points.length - 1,
    ])]
    return {
      width,
      height,
      left,
      top,
      plotHeight,
      line,
      area,
      maximum,
      coordinates,
      labels: labelIndexes.map((index) => ({
        x: coordinates[index].x,
        label: new Intl.DateTimeFormat('fr-FR', interval === 'hour'
          ? { hour: '2-digit', minute: '2-digit' }
          : { day: '2-digit', month: '2-digit' },
        ).format(new Date(points[index].timestamp)),
      })),
    }
  }, [points, interval])

  if (!chart) {
    return <div className="chart-empty">Aucune transaction sur cette période.</div>
  }

  const yValues = [chart.maximum, Math.round(chart.maximum / 2), 0]
  return (
    <div className="timeline-chart">
      <svg
        className="timeline-svg"
        viewBox={`0 0 ${chart.width} ${chart.height}`}
        role="img"
        aria-label="Transactions au fil du temps"
      >
        <defs>
          <linearGradient id="transaction-area" x1="0" x2="0" y1="0" y2="1">
            <stop offset="0%" stopColor="#2d6cf0" stopOpacity="0.22" />
            <stop offset="100%" stopColor="#2d6cf0" stopOpacity="0.015" />
          </linearGradient>
        </defs>
        {yValues.map((value, index) => {
          const y = chart.top + (index / 2) * chart.plotHeight
          return (
            <g key={`${value}-${index}`}>
              <line
                x1={chart.left}
                x2={chart.width - 6}
                y1={y}
                y2={y}
                className="chart-grid-line"
              />
              <text x="0" y={y + 4} className="chart-axis-label">
                {compactNumber(value)}
              </text>
            </g>
          )
        })}
        <path d={chart.area} fill="url(#transaction-area)" />
        <path d={chart.line} className="chart-line" />
        {chart.coordinates.length > 0 && (
          <circle
            cx={chart.coordinates[Math.floor(chart.coordinates.length / 2)].x}
            cy={chart.coordinates[Math.floor(chart.coordinates.length / 2)].y}
            className="chart-current-point"
            r="5"
          />
        )}
        {chart.labels.map((label, index) => (
          <text
            key={`${label.label}-${index}`}
            x={label.x}
            y={chart.height - 4}
            textAnchor={index === 0 ? 'start' : index === chart.labels.length - 1 ? 'end' : 'middle'}
            className="chart-axis-label"
          >
            {label.label}
          </text>
        ))}
      </svg>
    </div>
  )
}

function LevelChart({ levels }: { levels: DashboardBucket[] }) {
  const values = levels.filter((level) => level.count > 0)
  const total = values.reduce((sum, level) => sum + level.count, 0)
  const radius = 48
  const circumference = 2 * Math.PI * radius

  if (total === 0) {
    return <div className="chart-empty">Aucun niveau de log disponible.</div>
  }

  return (
    <div className="levels-chart">
      <div className="donut-wrap">
        <svg viewBox="0 0 140 140" role="img" aria-label="Répartition des logs par niveau">
          <circle
            cx="70"
            cy="70"
            r={radius}
            fill="none"
            stroke="#edf1f8"
            strokeWidth="16"
          />
          {values.map((level, index) => {
            const length = (level.count / total) * circumference
            const previousCount = values
              .slice(0, index)
              .reduce((sum, previous) => sum + previous.count, 0)
            const offset = (previousCount / total) * circumference
            return (
              <circle
                key={level.name}
                cx="70"
                cy="70"
                r={radius}
                fill="none"
                stroke={levelColors[level.name.toUpperCase()] ?? '#96a6be'}
                strokeWidth="16"
                strokeDasharray={`${length} ${circumference - length}`}
                strokeDashoffset={-offset}
                transform="rotate(-90 70 70)"
              />
            )
          })}
        </svg>
        <div className="donut-center">
          <strong>{compactNumber(total)}</strong>
          <span>événements</span>
        </div>
      </div>
      <ul className="level-legend">
        {values.map((level) => (
          <li key={level.name}>
            <span
              className="legend-dot"
              style={{ backgroundColor: levelColors[level.name.toUpperCase()] ?? '#96a6be' }}
            />
            <span className="legend-name">{level.name}</span>
            <strong>{percentage((level.count / total) * 100, 0)}</strong>
          </li>
        ))}
      </ul>
    </div>
  )
}

function SummaryMetric({
  label,
  value,
  comparison,
  inverse,
  comparisonUnit = 'points',
}: {
  label: string
  value: string
  comparison: number | null
  inverse?: boolean
  comparisonUnit?: 'points' | 'percent'
}) {
  const goodChange = comparison !== null
    && (comparison === 0 || (comparison > 0) !== Boolean(inverse))
  const changeClass = comparison === null
    ? 'neutral'
    : goodChange
      ? 'positive'
      : 'negative'

  return (
    <div className="summary-metric">
      <div className="summary-heading">
        <span>{label}</span>
        <small className={changeClass}>
          {comparison === null
            ? '—'
            : comparisonUnit === 'percent'
              ? changeLabel(comparison)
              : rangeLabel(comparison)}
        </small>
      </div>
      <strong>{value}</strong>
    </div>
  )
}

function Dashboard({ onNavigate }: { onNavigate: () => void }) {
  const [period, setPeriod] = useState<DashboardPeriod>('all')
  const [customStart, setCustomStart] = useState(() => localDateTimeValue(
    new Date(Date.now() - 24 * 60 * 60 * 1000),
  ))
  const [customEnd, setCustomEnd] = useState(() => localDateTimeValue(new Date()))
  const [refreshKey, setRefreshKey] = useState(0)
  const { stats, error, loading, updatedAt } = useDashboardStats(
    period,
    customStart,
    customEnd,
    refreshKey,
  )

  const updatedLabel = updatedAt
    ? `Données actualisées à ${new Intl.DateTimeFormat('fr-FR', {
      hour: '2-digit',
      minute: '2-digit',
    }).format(updatedAt)}`
    : 'Connexion aux statistiques…'

  return (
    <main className="dashboard-page">
      <div className="dashboard-toolbar">
        <div className="data-freshness" aria-live="polite">
          <span className={`freshness-dot ${error ? 'has-error' : ''}`} />
          <span>{error ? 'Données indisponibles' : updatedLabel}</span>
        </div>
        <div className="period-controls" role="group" aria-label="Période des statistiques">
          {periods.map((option) => (
            <button
              aria-pressed={period === option.value}
              className={`period-button ${period === option.value ? 'is-selected' : ''}`}
              key={option.value}
              onClick={() => setPeriod(option.value)}
              type="button"
            >
              {option.value === 'custom' && <Icon name="clock" size={15} />}
              {option.label}
            </button>
          ))}
          <button
            className="refresh-button"
            type="button"
            aria-label="Actualiser les statistiques"
            onClick={() => setRefreshKey((key) => key + 1)}
            disabled={loading}
          >
            <Icon name="refresh" size={18} />
          </button>
        </div>
      </div>

      {period === 'custom' && (
        <div className="custom-range">
          <label>
            Du
            <input
              type="datetime-local"
              value={customStart}
              onChange={(event) => setCustomStart(event.target.value)}
            />
          </label>
          <label>
            Au
            <input
              type="datetime-local"
              value={customEnd}
              onChange={(event) => setCustomEnd(event.target.value)}
            />
          </label>
        </div>
      )}

      {error && (
        <div className="dashboard-error" role="alert">
          <Icon name="error" size={18} />
          <div>
            <strong>Impossible de charger le tableau de bord</strong>
            <p>{error} Vérifiez que le backend est démarré et accessible.</p>
          </div>
          <button type="button" onClick={() => setRefreshKey((key) => key + 1)}>
            Réessayer
          </button>
        </div>
      )}

      {stats?.partial && (
        <div className="dashboard-notice" role="status">
          Certaines statistiques de conversion sont partielles pour cette période.
        </div>
      )}

      <section className="metrics-grid" aria-label="Indicateurs clés">
        {metricCards.map((card) => (
          <MetricCard
            comparison={stats?.comparison[card.comparisonKey] ?? null}
            icon={card.icon}
            key={card.key}
            label={card.label}
            positiveIsGood={card.positiveIsGood}
            tone={card.tone}
            value={stats?.current[card.key] ?? null}
          />
        ))}
      </section>

      <section className="summary-strip" aria-label="Indicateurs de performance">
        <SummaryMetric
          comparison={stats?.comparison.conversion_rate_points ?? null}
          label="Taux de conversion"
          value={percentage(stats?.current.conversion_rate ?? null)}
        />
        <SummaryMetric
          comparison={stats?.comparison.cart_abandonment_rate_points ?? null}
          inverse
          label="Abandon du panier"
          value={percentage(stats?.current.cart_abandonment_rate ?? null)}
        />
        <SummaryMetric
          comparison={stats?.comparison.average_processing_time_percent ?? null}
          comparisonUnit="percent"
          inverse
          label="Traitement moyen"
          value={stats?.current.average_processing_time_ms === null
            || stats?.current.average_processing_time_ms === undefined
            ? '—'
            : `${new Intl.NumberFormat('fr-FR', {
              maximumFractionDigits: 2,
            }).format(stats.current.average_processing_time_ms / 1000)} s`}
        />
        <SummaryMetric
          comparison={stats?.comparison.availability_rate_points ?? null}
          label="Disponibilité plateforme"
          value={percentage(stats?.current.availability_rate ?? null, 2)}
        />
      </section>

      <section className="charts-grid" aria-label="Graphiques">
        <article className="panel timeline-panel">
          <div className="panel-heading">
            <div>
              <h2>Transactions au fil du temps</h2>
              <p>
                {period === 'all'
                  ? 'Évolution sur toutes les périodes'
                  : period === 'today'
                    ? 'Évolution sur les dernières 24 heures'
                    : `Évolution sur ${period === '7d' ? '7 jours' : period === '30d' ? '30 jours' : 'la période sélectionnée'}`}
              </p>
            </div>
            <button
              className="report-link"
              type="button"
              onClick={onNavigate}
            >
              Voir les logs
              <Icon name="arrow" size={16} />
            </button>
          </div>
          {loading && !stats ? (
            <div className="chart-loading" aria-label="Chargement du graphique" />
          ) : (
            <TimelineChart
              interval={stats?.interval ?? 'hour'}
              points={stats?.transactions_timeline ?? []}
            />
          )}
        </article>

        <article className="panel levels-panel">
          <div className="panel-heading">
            <div>
              <h2>Logs par niveau</h2>
              <p>
                {stats
                  ? `${fullNumber(stats.current.total_logs)} événements sur la période`
                  : 'Répartition des niveaux de sévérité'}
              </p>
            </div>
            <button
              className="panel-menu-button"
              type="button"
              aria-label="Plus d'options"
              onClick={() => setRefreshKey((key) => key + 1)}
            >
              <Icon name="dots" size={20} />
            </button>
          </div>
          {loading && !stats ? (
            <div className="chart-loading donut-loading" aria-label="Chargement du graphique" />
          ) : (
            <LevelChart levels={stats?.levels ?? []} />
          )}
        </article>
      </section>

      <section className="dashboard-footnote">
        <span className="footnote-indicator" />
        <span>Les statistiques sont calculées à partir des logs indexés dans Elasticsearch.</span>
      </section>
    </main>
  )
}

export { Dashboard }
