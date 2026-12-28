import type { ReactNode } from 'react'

export type IconName =
  | 'activity'
  | 'alert'
  | 'bars'
  | 'bell'
  | 'calendar'
  | 'chart'
  | 'chevron'
  | 'clock'
  | 'close'
  | 'dots'
  | 'error'
  | 'grid'
  | 'history'
  | 'menu'
  | 'refresh'
  | 'search'
  | 'settings'
  | 'upload'
  | 'logs'
  | 'arrow'

interface IconProps {
  name: IconName
  size?: number
  strokeWidth?: number
}

const iconContent: Record<IconName, ReactNode> = {
  activity: <path d="M3 12h4l3-8 4 16 3-8h4" />,
  alert: (
    <>
      <path d="m12 3 9 17H3L12 3Z" />
      <path d="M12 9v4m0 3h.01" />
    </>
  ),
  bars: (
    <>
      <path d="M5 19V11" strokeWidth="3" />
      <path d="M12 19V5" strokeWidth="3" />
      <path d="M19 19V8" strokeWidth="3" />
    </>
  ),
  bell: (
    <>
      <path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9" />
      <path d="M10 21h4" />
    </>
  ),
  calendar: (
    <>
      <rect x="3" y="5" width="18" height="16" rx="2" />
      <path d="M16 3v4M8 3v4M3 10h18" />
    </>
  ),
  chart: (
    <>
      <path d="M4 20V10m6 10V4m6 16v-7m6 7H2" />
    </>
  ),
  chevron: <path d="m9 18 6-6-6-6" />,
  clock: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 7v5l3 2" />
    </>
  ),
  close: <path d="m6 6 12 12M18 6 6 18" />,
  dots: (
    <>
      <circle cx="5" cy="12" r="1" />
      <circle cx="12" cy="12" r="1" />
      <circle cx="19" cy="12" r="1" />
    </>
  ),
  error: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="m9 9 6 6m0-6-6 6" />
    </>
  ),
  grid: (
    <>
      <rect x="3" y="3" width="7" height="7" rx="1" />
      <rect x="14" y="3" width="7" height="7" rx="1" />
      <rect x="3" y="14" width="7" height="7" rx="1" />
      <rect x="14" y="14" width="7" height="7" rx="1" />
    </>
  ),
  history: (
    <>
      <path d="M3 12a9 9 0 1 0 3-6.7L3 8" />
      <path d="M3 3v5h5m4-1v5l3 2" />
    </>
  ),
  menu: <path d="M4 6h16M4 12h16M4 18h16" />,
  refresh: (
    <>
      <path d="M20 7v5h-5M4 17v-5h5" />
      <path d="M5.5 9A7 7 0 0 1 18 6l2 2M4 16l2 2a7 7 0 0 0 12.5-3" />
    </>
  ),
  search: (
    <>
      <circle cx="10.8" cy="10.8" r="7.3" />
      <path d="m16.2 16.2 4.3 4.3" />
    </>
  ),
  settings: (
    <>
      <circle cx="12" cy="12" r="3" />
      <path d="m19.4 15 .1.1 1.1.9-1 1.8-1.4-.5a8 8 0 0 1-1.6.9l-.2 1.5h-2.1l-.2-1.5a8 8 0 0 1-1.8 0l-.9 1.2-1.8-1 .5-1.4a8 8 0 0 1-.9-1.6l-1.5-.2v-2.1l1.5-.2a8 8 0 0 1 .1-1.8l-1.3-.9 1-1.8 1.4.5a8 8 0 0 1 1.6-.9l.2-1.5h2.1l.2 1.5a8 8 0 0 1 1.8 0l.9-1.2 1.8 1-.5 1.4a8 8 0 0 1 .9 1.6l1.5.2v2.1l-1.5.2a8 8 0 0 1-.1 1.8Z" />
    </>
  ),
  upload: (
    <>
      <path d="M12 16V4m-5 5 5-5 5 5" />
      <path d="M5 14v5a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-5" />
    </>
  ),
  logs: (
    <>
      <path d="M5 4h14M5 9h14M5 14h9M5 19h9" />
      <circle cx="18" cy="17" r="3" />
      <path d="m20.2 19.2 1.3 1.3" />
    </>
  ),
  arrow: <path d="M5 12h14m-6-6 6 6-6 6" />,
}

export function Icon({ name, size = 20, strokeWidth = 1.8 }: IconProps) {
  return (
    <svg
      aria-hidden="true"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={strokeWidth}
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      {iconContent[name]}
    </svg>
  )
}
