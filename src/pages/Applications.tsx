import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { Activity, Plus, Search } from 'lucide-react'
import { dashboardService, getErrorMessage, type ApplicationInput } from '../services/dashboardService'
import type { Application, Trace } from '../types'
import { Pagination } from '../components/Pagination'

const PAGE_SIZE = 25

export function ApplicationsPage() {
  const navigate = useNavigate()
  const [applications, setApplications] = useState<Application[]>([])
  const [search, setSearch] = useState('')
  const [env, setEnv] = useState('')
  const [page, setPage] = useState(1)
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [showForm, setShowForm] = useState(false)
  const [saving, setSaving] = useState(false)
  const [formError, setFormError] = useState('')
  const [form, setForm] = useState<ApplicationInput>({ name: '', environment: 'Development', framework: '' })

  useEffect(() => {
    let active = true
    setLoading(true)
    dashboardService.getApplications({ page, page_size: PAGE_SIZE, q: search || undefined, environment: env || undefined })
      .then(result => { if (active) { setApplications(result.items); setTotal(result.total); setError('') } })
      .catch(e => { if (active) setError(getErrorMessage(e, 'Unable to load applications')) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [page, search, env])

  async function createApplication(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSaving(true)
    setFormError('')
    try {
      await dashboardService.createApplication({ ...form, name: form.name.trim(), framework: form.framework?.trim() || undefined })
      setShowForm(false)
      setForm({ name: '', environment: 'Development', framework: '' })
      setPage(1)
      const result = await dashboardService.getApplications({ page: 1, page_size: PAGE_SIZE, q: search || undefined, environment: env || undefined })
      setApplications(result.items)
      setTotal(result.total)
    } catch (e) { setFormError(getErrorMessage(e, 'Could not create application')) }
    finally { setSaving(false) }
  }

  return <>
    <div className="page-title-row"><div><h2>Applications</h2><p>Registered applications and trace-derived service health</p></div><button className="primary-btn" onClick={() => setShowForm(v => !v)}><Plus size={14}/>Add application</button></div>
    {showForm && <section className="card" style={{ marginBottom: 12 }}><div className="card-header"><h3>Register application</h3></div><form className="card-body" onSubmit={createApplication}>
      <div className="toolbar"><label className="field">Name<input required minLength={1} maxLength={255} value={form.name} onChange={e => setForm(v => ({ ...v, name: e.target.value }))}/></label><label className="field">Environment<select value={form.environment} onChange={e => setForm(v => ({ ...v, environment: e.target.value as ApplicationInput['environment'] }))}><option>Development</option><option>Staging</option><option>Production</option></select></label><label className="field">Framework<input maxLength={255} value={form.framework} onChange={e => setForm(v => ({ ...v, framework: e.target.value }))}/></label></div>
      {formError && <p role="alert" className="error-text">{formError}</p>}<div style={{ display: 'flex', gap: 8 }}><button className="primary-btn" disabled={saving}>{saving ? 'Saving…' : 'Create application'}</button><button type="button" className="secondary-btn" onClick={() => setShowForm(false)}>Cancel</button></div>
    </form></section>}
    <div className="toolbar"><label className="field"><Search size={14}/><input value={search} onChange={e => { setPage(1); setSearch(e.target.value) }} placeholder="Search applications"/></label><label className="field"><select value={env} onChange={e => { setPage(1); setEnv(e.target.value) }}><option value="">All environments</option><option>Production</option><option>Staging</option><option>Development</option></select></label></div>
    {error ? <section className="card card-body" role="alert">Unable to load applications: {error}<button className="secondary-btn" onClick={() => window.location.reload()}>Retry</button></section> : loading ? <section className="card card-body">Loading applications…</section> : <section className="card"><div className="table-wrap"><table><thead><tr><th>Application</th><th>Environment</th><th>Framework</th><th>Requests</th><th>Avg latency</th><th>Error rate</th><th>Last trace</th></tr></thead><tbody>{applications.map(a=><tr className="clickable" key={a.id} onClick={()=>navigate('/applications/'+a.id)}><td><strong>{a.name}</strong></td><td>{a.environment}</td><td>{a.framework}</td><td>{a.requests.toLocaleString()}</td><td>{Math.round(a.latency)} ms</td><td>{a.errorRate.toFixed(2)}%</td><td className="muted">{a.lastActivity ? new Date(a.lastActivity).toLocaleString() : 'No traces'}</td></tr>)}</tbody></table></div>{applications.length===0&&<div className="card-body muted">No applications found.</div>}<Pagination page={page} pageSize={PAGE_SIZE} total={total} onChange={setPage}/></section>}
  </>
}

export function ApplicationDetail() {
  const { id } = useParams()
  const [app, setApp] = useState<Application>()
  const [traces, setTraces] = useState<Trace[]>([])
  const [page, setPage] = useState(1)
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const navigate = useNavigate()
  useEffect(() => {
    if (!id) return
    let active = true
    setLoading(true)
    Promise.all([dashboardService.getApplication(id), dashboardService.getApplicationTraces(id, { page, page_size: PAGE_SIZE })])
      .then(([application, result]) => { if (active) { setApp(application); setTraces(result.items); setTotal(result.total); setError('') } })
      .catch(e => { if (active) setError(getErrorMessage(e, 'Unable to load application')) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [id, page])
  if (loading) return <section className="card card-body">Loading application…</section>
  if (error) return <section className="card card-body" role="alert">{error}</section>
  if (!app) return <section className="card card-body">Application not found.</section>
  return <><div className="page-title-row"><div><h2>{app.name}</h2><p>{app.environment} · {app.framework}</p></div><button className="secondary-btn" onClick={()=>navigate('/applications')}>Back to applications</button></div><div className="grid-3">{[['Requests',app.requests.toLocaleString()],['Average latency',Math.round(app.latency)+' ms'],['Error rate',app.errorRate.toFixed(2)+'%']].map(([k,v])=><section className="card kpi" key={k}><div className="kpi-top">{k}<Activity size={14}/></div><div className="kpi-value">{v}</div></section>)}</div><div style={{height:12}}/><section className="card"><div className="card-header"><h3>Traces</h3></div><div className="table-wrap"><table><thead><tr><th>Trace</th><th>Model</th><th>Status</th><th>Latency</th><th>Tokens</th><th>Started</th></tr></thead><tbody>{traces.map(t=><tr className="clickable" key={t.id} onClick={()=>navigate('/traces/'+t.id)}><td>{t.name}</td><td>{t.model}</td><td>{t.status}</td><td>{t.latency} ms</td><td>{t.inputTokens+t.outputTokens}</td><td>{new Date(t.timestamp).toLocaleString()}</td></tr>)}</tbody></table></div>{traces.length===0&&<div className="card-body muted">No traces have been recorded for this application.</div>}<Pagination page={page} pageSize={PAGE_SIZE} total={total} onChange={setPage}/></section></>
}
