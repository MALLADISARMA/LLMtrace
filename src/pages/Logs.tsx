import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Search } from 'lucide-react'
import { dashboardService, getErrorMessage } from '../services/dashboardService'
import type { Application, LogEntry } from '../types'
import { Pagination } from '../components/Pagination'

const PAGE_SIZE = 25
export function LogsPage() {
  const navigate = useNavigate()
  const [logs, setLogs] = useState<LogEntry[]>([])
  const [apps, setApps] = useState<Application[]>([])
  const [query, setQuery] = useState('')
  const [level, setLevel] = useState('')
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
    dashboardService.getLogs({ page, page_size: PAGE_SIZE, q: query || undefined, level: level || undefined,
      application_id: app || undefined, trace_id: traceId || undefined })
      .then(r => { if (active) { setLogs(r.items); setTotal(r.total); setError('') } })
      .catch(e => { if (active) setError(getErrorMessage(e, 'Unable to load logs')) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [query, level, app, traceId, page])
  const setFilter = (setter: (value: string) => void) => (value: string) => { setPage(1); setter(value) }
  return <><div className="page-title-row"><div><h2>Logs</h2><p>Persisted application and trace logs</p></div></div>
    <div className="toolbar"><label className="field"><Search size={14}/><input value={query} onChange={e=>setFilter(setQuery)(e.target.value)} placeholder="Search log messages"/></label>
      <label className="field"><select value={level} onChange={e=>setFilter(setLevel)(e.target.value)}><option value="">All levels</option><option>DEBUG</option><option>INFO</option><option>WARN</option><option>ERROR</option></select></label>
      <label className="field"><select value={app} onChange={e=>setFilter(setApp)(e.target.value)}><option value="">All applications</option>{apps.map(a=><option key={a.id} value={a.id}>{a.name}</option>)}</select></label>
      <label className="field"><input value={traceId} onChange={e=>setFilter(setTraceId)(e.target.value)} placeholder="Filter trace UUID"/></label>
    </div>
    {error ? <section className="card card-body" role="alert">Unable to load logs: {error}<button className="secondary-btn" onClick={()=>window.location.reload()}>Retry</button></section> : loading ? <section className="card card-body">Loading logs…</section> : <section className="card"><div className="table-wrap"><table><thead><tr><th>Timestamp</th><th>Level</th><th>Application</th><th>Trace</th><th>Message</th><th>Metadata</th></tr></thead><tbody>{logs.map(l=><tr key={l.id}><td>{new Date(l.timestamp).toLocaleString()}</td><td><span className={`badge ${l.level==='ERROR'?'error':l.level==='WARN'?'warning':'success'}`}>{l.level}</span></td><td>{l.application}</td><td>{l.traceId?<button className="link-btn mono" onClick={()=>navigate('/traces/'+l.traceId)}>{l.traceId.slice(0,8)}…</button>:'—'}</td><td>{l.message}</td><td><details><summary>View</summary><pre className="code-block">{JSON.stringify(l.metadata,null,2)}</pre></details></td></tr>)}</tbody></table></div>{logs.length===0&&<div className="card-body muted">No logs match these filters.</div>}<Pagination page={page} pageSize={PAGE_SIZE} total={total} onChange={setPage}/></section>}
  </>
}
