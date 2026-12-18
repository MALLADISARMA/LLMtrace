import { useEffect, useState } from 'react'
import { Area, AreaChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { dashboardService, getErrorMessage, type MetricsSummary } from '../services/dashboardService'
import type { Application } from '../types'

const tooltip={contentStyle:{background:'#101620',border:'1px solid #202a38',borderRadius:7,fontSize:11},labelStyle:{color:'#8d99aa'}}
const periods = [{ label: 'Last 24 hours', hours: 24 }, { label: 'Last 7 days', hours: 168 }, { label: 'Last 30 days', hours: 720 }]
export function MetricsPage() {
  const [apps, setApps] = useState<Application[]>([])
  const [app, setApp] = useState('')
  const [hours, setHours] = useState(24)
  const [summary, setSummary] = useState<MetricsSummary>()
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  useEffect(() => { dashboardService.getApplications({ page_size: 200 }).then(r => setApps(r.items)).catch(() => {}) }, [])
  useEffect(() => {
    let active = true
    setLoading(true)
    const to = new Date().toISOString()
    const from = new Date(Date.now() - hours * 3600_000).toISOString()
    dashboardService.getMetricsSummary({ application_id: app || undefined, from, to })
      .then(value => { if (active) { setSummary(value); setError('') } })
      .catch(e => { if (active) setError(getErrorMessage(e, 'Unable to load metrics')) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [app, hours])
  if (loading && !summary) return <section className="card card-body">Loading metrics…</section>
  if (error && !summary) return <section className="card card-body" role="alert">Unable to load metrics: {error}<button className="secondary-btn" onClick={()=>window.location.reload()}>Retry</button></section>
  const stats = summary
  return <><div className="page-title-row"><div><h2>Metrics</h2><p>Trace-derived request, latency, error and usage aggregates</p></div></div>
    <div className="toolbar"><label className="field"><select value={app} onChange={e=>setApp(e.target.value)}><option value="">All applications</option>{apps.map(a=><option key={a.id} value={a.id}>{a.name}</option>)}</select></label><label className="field"><select value={hours} onChange={e=>setHours(Number(e.target.value))}>{periods.map(p=><option key={p.hours} value={p.hours}>{p.label}</option>)}</select></label></div>
    {error&&<p role="alert" className="error-text">Could not refresh metrics: {error}</p>}
    {!stats ? <section className="card card-body">No metrics available.</section> : <>
      <div className="kpi-grid">{[['Applications',stats.total_applications],['Requests',stats.total_requests],['Average latency',`${Math.round(stats.average_latency_ms)} ms`],['Error rate',`${stats.error_rate.toFixed(2)}%`],['Tokens',stats.total_tokens.toLocaleString()],['Prompt tokens',stats.prompt_tokens.toLocaleString()],['Completion tokens',stats.completion_tokens.toLocaleString()],['Submitted estimated cost',`$${stats.estimated_cost.toFixed(4)}`]].map(([k,v])=><section className="card kpi" key={String(k)}><div className="kpi-top">{k}</div><div className="kpi-value">{v}</div></section>)}</div>
      <p className="muted" style={{fontSize:11}}>Cost is the sum of producer-submitted estimates. LLMTrace does not apply provider pricing.</p>
      <section className="card" style={{marginBottom:12}}><div className="card-header"><h3>Requests and errors by {stats.bucket}</h3></div><div style={{height:260,padding:12}}><ResponsiveContainer width="100%" height="100%"><AreaChart data={stats.request_trends}><CartesianGrid stroke="#202a38" strokeDasharray="3 3" vertical={false}/><XAxis dataKey="time" stroke="#667286" fontSize={10}/><YAxis stroke="#667286" fontSize={10}/><Tooltip {...tooltip}/><Area dataKey="requests" name="Requests" stroke="#8b7cf6" fill="#8b7cf6" fillOpacity={0.12}/><Area dataKey="errors" name="Errors" stroke="#ef7d86" fill="#ef7d86" fillOpacity={0.08}/></AreaChart></ResponsiveContainer></div></section>
      <section className="card"><div className="card-header"><h3>Latency and token usage by {stats.bucket}</h3></div><div style={{height:260,padding:12}}><ResponsiveContainer width="100%" height="100%"><LineChart data={stats.request_trends}><CartesianGrid stroke="#202a38" strokeDasharray="3 3" vertical={false}/><XAxis dataKey="time" stroke="#667286" fontSize={10}/><YAxis yAxisId="left" stroke="#667286" fontSize={10}/><YAxis yAxisId="right" orientation="right" stroke="#667286" fontSize={10}/><Tooltip {...tooltip}/><Line yAxisId="left" dataKey="latency" name="Average latency (ms)" stroke="#56c9d6" dot={false}/><Line yAxisId="right" dataKey="tokens" name="Tokens" stroke="#e9b65b" dot={false}/></LineChart></ResponsiveContainer></div></section>
    </>}
  </>
}
