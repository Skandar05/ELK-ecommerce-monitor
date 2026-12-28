export type DashboardPeriod = 'all' | 'today' | '7d' | '30d' | 'custom'

export interface DashboardSummary {
  total_logs: number
  transactions: number
  orders: number
  errors: number
  suspicious: number
  error_rate: number
  conversion_rate: number | null
  cart_abandonment_rate: number | null
  average_processing_time_ms: number | null
  availability_rate: number | null
}

export interface DashboardComparison {
  total_logs_percent: number | null
  transactions_percent: number | null
  errors_percent: number | null
  suspicious_percent: number | null
  conversion_rate_points: number | null
  cart_abandonment_rate_points: number | null
  average_processing_time_percent: number | null
  availability_rate_points: number | null
}

export interface DashboardBucket {
  name: string
  count: number
}

export interface DashboardTimelinePoint {
  timestamp: string
  count: number
}

export interface DashboardStats {
  period: DashboardPeriod
  from: string
  to: string
  interval: string
  current: DashboardSummary
  previous: DashboardSummary
  comparison: DashboardComparison
  partial: boolean
  transactions_timeline: DashboardTimelinePoint[]
  levels: DashboardBucket[]
  error_types: DashboardBucket[]
  services: DashboardBucket[]
  recent: unknown[]
}
