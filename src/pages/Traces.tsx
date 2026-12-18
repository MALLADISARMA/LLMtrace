import { useEffect, useState } from 'react'
import { useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { ArrowLeft, Search } from 'lucide-react'
import { dashboardService, getErrorMessage } from '../services/dashboardService'
import type { Application, Trace, TraceSpan } from '../types'
import { Pagination } from '../components/Pagination'
import { TraceWaterfall } from '../components/TraceWaterfall'

const PAGE_SIZE = 25
const ranges = [{ label: 'Last 24 hours', hours: 24 }, { label: 'Last 7 days', hours: 24 * 7 }, { label: 'Last 30 days', hours: 24 * 30 }, { label: 'All time', hours: 0 }]

export function TracesPage() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const queryParameter = searchParams.get('q') || ''
  const [traces, setTraces] = useState<Trace[]>([])
  const [applications, setApplications] = useState<Application[]>([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [query, setQuery] = useState(queryParameter)
  const [status, setStatus] = useState('')
  const [applicationId, setApplicationId] = useState('')
  const [range, setRange] = useState(24)
  const [sort, setSort] = useState<'start_time' | 'duration'>('start_time')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  useEffect(() => { dashboardService.getApplications({ page_size: 200 }).then(r => setApplications(r.items)).catch(() => {}) }, [])
  useEffect(() => { setQuery(queryParameter); setPage(1) }, [queryParameter])
  useEffect(() => {
    let active = true
    const from = range ? new Date(Date.now() - range * 3600_000).toISOString() : undefined
    setLoading(true)
    dashboardService.getTraces({ page, page_size: PAGE_SIZE, q: query || undefined, status: status || undefined,
      application_id: applicationId || undefined, from, sort, order: 'desc' })
      .then(r => { if (active) { setTraces(r.items); setTotal(r.total); setError('') } })
      .catch(e => { if (active) setError(getErrorMessage(e, 'Unable to load traces')) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [page, query, status, applicationId, range, sort])
  const resetPage = (setter: (value: string) => void) => (value: string) => { setPage(1); setter(value) }
  return <><div className="page-title-row"><div><h2>Traces</h2><p>Search and inspect persisted application requests</p></div></div>
    <div className="toolbar"><label className="field"><Search size={14}/><input value={query} onChange={e=>resetPage(setQuery)(e.target.value)} placeholder="Search trace name or ID"/></label>
      <label className="field"><select value={status} onChange={e=>resetPage(setStatus)(e.target.value)}><option value="">All statuses</option><option value="success">Success</option><option value="error">Error</option><option value="running">Running</option></select></label>
      <label className="field"><select value={applicationId} onChange={e=>resetPage(setApplicationId)(e.target.value)}><option value="">All applications</option>{applications.map(a=><option key={a.id} value={a.id}>{a.name}</option>)}</select></label>
      <label className="field"><select value={range} onChange={e=>{setPage(1);setRange(Number(e.target.value))}}>{ranges.map(r=><option key={r.label} value={r.hours}>{r.label}</option>)}</select></label>
      <label className="field"><select value={sort} onChange={e=>{setPage(1);setSort(e.target.value as typeof sort)}}><option value="start_time">Newest first</option><option value="duration">Longest first</option></select></label>
    </div>
    {error ? <section className="card card-body" role="alert">Unable to load traces: {error}<button className="secondary-btn" onClick={()=>window.location.reload()}>Retry</button></section> : loading ? <section className="card card-body">Loading traces…</section> : <section className="card"><div className="table-wrap"><table><thead><tr><th>Trace</th><th>Application</th><th>Model</th><th>Status</th><th>Duration</th><th>Tokens</th><th>Started</th></tr></thead><tbody>{traces.map(t=><tr key={t.id} className="clickable" onClick={()=>navigate('/traces/'+t.id)}><td>{t.name}<div className="muted mono" style={{fontSize:10}}>{t.externalId}</div></td><td>{t.application}</td><td>{t.model}</td><td><span className={`status ${t.status}`}><span className="status-dot"/>{t.status}</span></td><td>{t.latency} ms</td><td>{t.inputTokens+t.outputTokens}</td><td>{new Date(t.timestamp).toLocaleString()}</td></tr>)}</tbody></table></div>{traces.length===0&&<div className="card-body muted">No traces match these filters.</div>}<Pagination page={page} pageSize={PAGE_SIZE} total={total} onChange={setPage}/></section>}
  </>
}

export function TraceDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [trace, setTrace] = useState<Trace>()
  const [spans, setSpans] = useState<TraceSpan[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  useEffect(() => {
    if (!id) return
    let active = true
    setLoading(true)
    Promise.all([dashboardService.getTrace(id), dashboardService.getTraceSpans(id)])
      .then(([t, s]) => { if (active) { setTrace(t); setSpans(s); setError('') } })
      .catch(e => { if (active) setError(getErrorMessage(e, 'Unable to load trace')) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [id])
  if (loading) return <section className="card card-body">Loading trace…</section>
  if (error) return <section className="card card-body" role="alert">{error}</section>
  if (!trace) return <section className="card card-body">Trace not found.</section>
  return <><div className="page-title-row"><div><h2>{trace.name}</h2><p>{trace.application} · {trace.externalId}</p></div><button className="secondary-btn" onClick={()=>navigate('/traces')}><ArrowLeft size={13}/>Back to traces</button></div>
    <section className="card" style={{marginBottom:12}}><div className="card-header"><h3>Trace summary</h3><span className={`status ${trace.status}`}><span className="status-dot"/>{trace.status}</span></div><div className="card-body"><div className="grid-3">{[['Started',new Date(trace.timestamp).toLocaleString()],['Duration',`${trace.latency} ms`],['Model',trace.model],['Prompt tokens',trace.inputTokens],['Completion tokens',trace.outputTokens],['Total tokens',trace.inputTokens+trace.outputTokens]].map(([k,v])=><div className="health-row" key={String(k)}><span className="muted">{k}</span><strong>{v}</strong></div>)}</div></div></section>
    <section className="card"><div className="card-header"><h3>Span waterfall</h3><span className="muted">{spans.length} spans · relative start and duration</span></div><div className="card-body"><TraceWaterfall spans={spans}/></div></section>
    <p className="muted" style={{fontSize:11}}>Prompt and response content is not included by the Gemini example.</p>
  </>
}
