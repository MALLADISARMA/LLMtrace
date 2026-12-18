import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Search } from 'lucide-react'
import { dashboardService, getErrorMessage } from '../services/dashboardService'
import type { Application, EventEntry } from '../types'
import { Pagination } from '../components/Pagination'

const PAGE_SIZE = 25
export function EventsPage() {
  const navigate = useNavigate()
  const [events, setEvents] = useState<EventEntry[]>([])
  const [apps, setApps] = useState<Application[]>([])
  const [query, setQuery] = useState('')
  const [severity, setSeverity] = useState('')
  const [app, setApp] = useState('')
  const [traceId, setTraceId] = useState('')
  const [page, setPage] = useState(1)
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  useEffect(() => { dashboardService.getApplications({ page_size: 200 }).then(r => setApps(r.items)).catch(() => {}) }, [])
  useEffect(() => {
    let active = true
    setLoading(true)
    dashboardService.getEvents({ page, page_size: PAGE_SIZE, q: query || undefined, severity: severity || undefined,
      application_id: app || undefined, trace_id: traceId || undefined })
      .then(r => { if (active) { setEvents(r.items); setTotal(r.total); setError('') } })
      .catch(e => { if (active) setError(getErrorMessage(e, 'Unable to load events')) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [query, severity, app, traceId, page])
  const setFilter = (setter: (value: string) => void) => (value: string) => { setPage(1); setter(value) }
  return <><div className="page-title-row"><div><h2>Events</h2><p>Persisted application events and trace associations</p></div></div>
    <div className="toolbar"><label className="field"><Search size={14}/><input value={query} onChange={e=>setFilter(setQuery)(e.target.value)} placeholder="Search event type or message"/></label>
      <label className="field"><select value={severity} onChange={e=>setFilter(setSeverity)(e.target.value)}><option value="">All severities</option><option>debug</option><option>info</option><option>warning</option><option>error</option><option>critical</option></select></label>
      <label className="field"><select value={app} onChange={e=>setFilter(setApp)(e.target.value)}><option value="">All applications</option>{apps.map(a=><option key={a.id} value={a.id}>{a.name}</option>)}</select></label>
      <label className="field"><input value={traceId} onChange={e=>setFilter(setTraceId)(e.target.value)} placeholder="Filter trace UUID"/></label>
    </div>
    {error ? <section className="card card-body" role="alert">Unable to load events: {error}<button className="secondary-btn" onClick={()=>window.location.reload()}>Retry</button></section> : loading ? <section className="card card-body">Loading events…</section> : <section className="card"><div className="table-wrap"><table><thead><tr><th>Timestamp</th><th>Severity</th><th>Event type</th><th>Application</th><th>Trace</th><th>Message</th><th>Metadata</th></tr></thead><tbody>{events.map(e=><tr key={e.id}><td>{new Date(e.timestamp).toLocaleString()}</td><td><span className={`badge ${e.severity==='critical'||e.severity==='error'?'error':e.severity==='warning'?'warning':'success'}`}>{e.severity}</span></td><td>{e.type}</td><td>{e.application}</td><td>{e.traceId?<button className="link-btn mono" onClick={()=>navigate('/traces/'+e.traceId)}>{e.traceId.slice(0,8)}…</button>:'—'}</td><td>{e.message}</td><td><details><summary>View</summary><pre className="code-block">{JSON.stringify(e.metadata,null,2)}</pre></details></td></tr>)}</tbody></table></div>{events.length===0&&<div className="card-body muted">No events match these filters.</div>}<Pagination page={page} pageSize={PAGE_SIZE} total={total} onChange={setPage}/></section>}
  </>
}
