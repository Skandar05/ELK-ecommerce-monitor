import { Icon } from './Icon'

interface TopBarProps {
  title: string
  subtitle: string
  onMenuClick: () => void
  email: string | null
  role: string | null
  onLogout: () => void
}

export function TopBar({ title, subtitle, onMenuClick, email, role, onLogout }: TopBarProps) {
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
        <button className="profile-button" type="button" aria-label="Se déconnecter" onClick={onLogout}>
          <span className="profile-avatar">{(email ?? 'Utilisateur').slice(0, 2).toUpperCase()}</span>
          <span className="profile-copy">
            <span className="profile-name">{email ?? 'Utilisateur'}</span>
            <span className="profile-role">{role === 'admin' ? 'Administrateur' : 'Analyste'}</span>
          </span>
          <span className="profile-chevron">
            <Icon name="chevron" size={16} />
          </span>
        </button>
      </div>
    </header>
  )
}
