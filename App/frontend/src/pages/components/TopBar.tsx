import { Icon } from './Icon'

interface TopBarProps {
  title: string
  subtitle: string
  onMenuClick: () => void
}

export function TopBar({ title, subtitle, onMenuClick }: TopBarProps) {
  return (
    <header className="topbar">
      <button
        className="mobile-menu-button"
        type="button"
        aria-label="Ouvrir le menu"
        onClick={onMenuClick}
      >
        <Icon name="menu" size={20} />
      </button>
      <div className="topbar-heading">
        <h1>{title}</h1>
        <p>{subtitle}</p>
      </div>

      <div className="topbar-actions">
        <button className="icon-button" type="button" aria-label="Notifications">
          <Icon name="bell" size={19} />
          <span className="notification-dot" />
        </button>
        <button className="profile-button" type="button" aria-label="Profil de Alex Martin">
          <span className="profile-avatar">AM</span>
          <span className="profile-copy">
            <span className="profile-name">Alex Martin</span>
            <span className="profile-role">Administrateur</span>
          </span>
          <span className="profile-chevron">
            <Icon name="chevron" size={16} />
          </span>
        </button>
      </div>
    </header>
  )
}
