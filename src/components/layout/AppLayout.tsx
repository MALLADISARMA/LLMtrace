import { useState, type ReactNode, type KeyboardEvent } from 'react'
import { NavLink, useLocation, useNavigate } from 'react-router-dom'
import {
  Activity, Blocks, ChartNoAxesCombined, FlaskConical, LayoutDashboard, Menu, PanelLeftClose,
  PanelLeftOpen, Radio, ScrollText, Settings, Stethoscope, TriangleAlert, Workflow, Search,
} from 'lucide-react'

type NavItem = { label: string; path: string; icon: typeof LayoutDashboard }
const nav: { section: string; items: NavItem[] }[] = [
  { section: 'Main', items: [{ label: 'Overview', path: '/', icon: LayoutDashboard }, { label: 'Applications', path: '/applications', icon: Blocks }, { label: 'Pipelines', path: '/pipelines', icon: Workflow }] },
  { section: 'Observability', items: [{ label: 'Traces', path: '/traces', icon: Activity }, { label: 'Logs', path: '/logs', icon: ScrollText }, { label: 'Events', path: '/events', icon: Radio }, { label: 'Metrics', path: '/metrics', icon: ChartNoAxesCombined }] },
  { section: 'Testing & Reliability', items: [{ label: 'Test Runs', path: '/test-runs', icon: FlaskConical }, { label: 'Incidents', path: '/incidents', icon: TriangleAlert }, { label: 'AI Diagnosis', path: '/diagnosis', icon: Stethoscope }] },
  { section: 'Configuration', items: [{ label: 'Settings', path: '/settings', icon: Settings }] },
]

export function AppLayout({ children }: { children: ReactNode }) {
  const [collapsed, setCollapsed] = useState(false)
  const [mobileOpen, setMobileOpen] = useState(false)
  const [search, setSearch] = useState('')
  const location = useLocation()
  const navigate = useNavigate()
  const title = nav.flatMap(section => section.items).find(item => item.path === '/' ? location.pathname === '/' : location.pathname.startsWith(item.path + '/') || location.pathname === item.path)?.label || 'Overview'
  const onSearchKey = (event: KeyboardEvent<HTMLInputElement>) => {
    if (event.key === 'Enter' && search.trim()) {
      navigate(`/traces?q=${encodeURIComponent(search.trim())}`)
      setSearch('')
    }
  }
  const workspace = localStorage.getItem('llmtrace.workspace') || 'Personal workspace'
  return <div className="app-shell">
    <aside className={`sidebar ${collapsed ? 'collapsed' : ''} ${mobileOpen ? 'mobile-open' : ''}`}>
      <div className="brand"><div className="brand-mark">LT</div><span className="brand-name">LLMTrace</span></div>
      <nav className="nav-scroll">{nav.map(section => <div key={section.section}><div className="nav-section">{section.section}</div>{section.items.map(({ label, path, icon: Icon }) => {
        const active = path === '/' ? location.pathname === '/' : location.pathname.startsWith(path)
        return <NavLink key={path} to={path} className={`nav-link ${active ? 'active' : ''}`} onClick={() => setMobileOpen(false)}><Icon size={16}/><span className="nav-label">{label}</span></NavLink>
      })}</div>)}</nav>
      <button className="collapse-btn" onClick={() => setCollapsed(value => !value)} aria-label="Collapse sidebar">{collapsed ? <PanelLeftOpen size={16}/> : <PanelLeftClose size={16}/>}</button>
    </aside>
    {mobileOpen && <div className="mobile-overlay" onClick={() => setMobileOpen(false)}/>}
    <div className={`main-shell ${collapsed ? 'expanded' : ''}`}>
      <header className="topbar"><button className="icon-btn mobile-menu" onClick={() => setMobileOpen(value => !value)} aria-label="Open navigation"><Menu size={16}/></button><div className="page-heading"><div className="breadcrumbs">LLMTrace / {title}</div><h1>{title}</h1></div>
        <div className="top-actions"><label className="search"><Search size={14}/><input aria-label="Search traces" placeholder="Search traces; press Enter" value={search} onChange={event => setSearch(event.target.value)} onKeyDown={onSearchKey}/></label><span className="select-btn workspace-selector"><span className="workspace-avatar">{workspace.slice(0,1).toUpperCase()}</span>{workspace}</span></div>
      </header>
      <main className="content">{children}</main>
    </div>
  </div>
}
