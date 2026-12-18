import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ArrowUpRight, TriangleAlert, Activity, Coins, Zap, CheckCircle2, Server } from 'lucide-react'
import { Area, AreaChart, Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { dashboardService, getErrorMessage, type MetricsSummary } from '../services/dashboardService'
import type { Application, Trace } from '../types'

const tooltip={contentStyle:{background:'#101620',border:'1px solid #202a38',borderRadius:7,fontSize:11},labelStyle:{color:'#8d99aa'},itemStyle:{color:'#bdc7d5'}}
const windows = [{ label: '24 hours', hours: 24 }, { label: '7 days', hours: 168 }, { label: '30 days', hours: 720 }]
function ChartCard({title,children,height=220}:{title:string;children:React.ReactNode;height?:number}){return <section className="card"><div className="card-header"><h3>{title}</h3></div><div style={{height,padding:'12px'}}>{children}</div></section>}
export function Overview() {
  const navigate = useNavigate()
  const [hours, setHours] = useState(24)
  const [summary, setSummary] = useState<MetricsSummary>()
  const [applications, setApplications] = useState<Application[]>([])
  const [traces, setTraces] = useState<Trace[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  useEffect(() => {
    let active = true
    setLoading(true)
    const to = new Date().toISOString()
    const from = new Date(Date.now() - hours * 3600_000).toISOString()
    Promise.all([dashboardService.getMetricsSummary({ from, to }), dashboardService.getApplications({ page_size: 5 }), dashboardService.getTraces({ page_size: 5, from, sort: 'start_time' })])
      .then(([s,a,t]) => { if (active) { setSummary(s); setApplications(a.items); setTraces(t.items); setError('') } })
      .catch(e => { if (active) setError(getErrorMessage(e, 'Unable to load dashboard')) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [hours])
  if (loading && !summary) return <section className="card card-body">Loading live dashboard…</section>
  if (error && !summary) return <section className="card card-body" role="alert">Unable to load live data: {error}<button className="secondary-btn" onClick={()=>window.location.reload()}>Retry</button></section>
  if (!summary) return <section className="card card-body">No dashboard data available.</section>
  const kpis = [
    ['Applications', summary.total_applications.toLocaleString(), Activity], ['Requests', summary.total_requests.toLocaleString(), Server],
    ['Average latency', `${Math.round(summary.average_latency_ms)} ms`, Zap], ['Error rate', `${summary.error_rate.toFixed(2)}%`, TriangleAlert],
    ['Tokens', summary.total_tokens.toLocaleString(), CheckCircle2], ['Submitted estimated cost', `$${summary.estimated_cost.toFixed(4)}`, Coins],
  ] as const
  return <><div className="page-title-row"><div><h2>Overview</h2><p>Live trace-derived activity for the selected period</p></div><label className="field"><select value={hours} onChange={e=>setHours(Number(e.target.value))}>{windows.map(w=><option value={w.hours} key={w.hours}>Last {w.label}</option>)}</select></label></div>
    {error&&<p role="alert" className="error-text">Refresh failed: {error}</p>}
    <div className="kpi-grid">{kpis.map(([label,value,Icon])=><section className="card kpi" key={label}><div className="kpi-top"><span>{label}</span><Icon size={14}/></div><div className="kpi-value">{value}</div></section>)}</div>
    <p className="muted" style={{fontSize:11}}>Estimated cost is producer-submitted telemetry; no provider price calculation is applied.</p>
    <div className="chart-grid"><ChartCard title="Request volume"><ResponsiveContainer width="100%" height="100%"><AreaChart data={summary.request_trends}><defs><linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#8b7cf6" stopOpacity=".28"/><stop offset="95%" stopColor="#8b7cf6" stopOpacity="0"/></linearGradient></defs><CartesianGrid stroke="#202a38" strokeDasharray="3 3" vertical={false}/><XAxis dataKey="time" stroke="#667286" fontSize={10}/><YAxis stroke="#667286" fontSize={10}/><Tooltip {...tooltip}/><Area dataKey="requests" stroke="#8b7cf6" fill="url(#area)" strokeWidth={2}/></AreaChart></ResponsiveContainer></ChartCard><ChartCard title="Token usage"><ResponsiveContainer width="100%" height="100%"><AreaChart data={summary.request_trends}><CartesianGrid stroke="#202a38" strokeDasharray="3 3" vertical={false}/><XAxis dataKey="time" stroke="#667286" fontSize={10}/><YAxis stroke="#667286" fontSize={10}/><Tooltip {...tooltip}/><Area dataKey="tokens" name="Tokens" stroke="#56c9d6" fill="#56c9d6" fillOpacity={0.1}/></AreaChart></ResponsiveContainer></ChartCard></div>
    <div className="chart-grid equal"><ChartCard title="Average latency" height={190}><ResponsiveContainer width="100%" height="100%"><LineChart data={summary.request_trends}><CartesianGrid stroke="#202a38" strokeDasharray="3 3" vertical={false}/><XAxis dataKey="time" stroke="#667286" fontSize={10}/><YAxis stroke="#667286" fontSize={10}/><Tooltip {...tooltip}/><Line type="monotone" dataKey="latency" name="Latency (ms)" stroke="#56c9d6" strokeWidth={2} dot={false}/></LineChart></ResponsiveContainer></ChartCard><ChartCard title="Errors" height={190}><ResponsiveContainer width="100%" height="100%"><BarChart data={summary.request_trends}><CartesianGrid stroke="#202a38" strokeDasharray="3 3" vertical={false}/><XAxis dataKey="time" stroke="#667286" fontSize={10}/><YAxis stroke="#667286" fontSize={10}/><Tooltip {...tooltip}/><Bar dataKey="errors" fill="#ef7d86" radius={[3,3,0,0]}/></BarChart></ResponsiveContainer></ChartCard></div>
    <div className="bottom-grid"><section className="card"><div className="card-header"><h3>Recent traces</h3><button className="secondary-btn" onClick={()=>navigate('/traces')}>View all <ArrowUpRight size={12}/></button></div><div className="table-wrap"><table><thead><tr><th>Trace</th><th>Application</th><th>Status</th><th>Latency</th><th>Tokens</th><th>Time</th></tr></thead><tbody>{traces.map(t=><tr key={t.id} className="clickable" onClick={()=>navigate('/traces/'+t.id)}><td>{t.name}</td><td>{t.application}</td><td>{t.status}</td><td>{t.latency} ms</td><td>{t.inputTokens+t.outputTokens}</td><td>{new Date(t.timestamp).toLocaleString()}</td></tr>)}</tbody></table></div>{traces.length===0&&<div className="card-body muted">No recent traces for this period.</div>}</section><section className="card"><div className="card-header"><h3>Applications</h3><button className="secondary-btn" onClick={()=>navigate('/applications')}>View all</button></div><div className="card-body">{applications.map(a=><div className="health-row" key={a.id}><div className="health-app"><div style={{fontSize:12}}>{a.name}</div><div className="muted" style={{fontSize:10}}>{a.requests.toLocaleString()} requests</div></div><span>{a.errorRate.toFixed(2)}% errors</span></div>)}{applications.length===0&&<span className="muted">No applications registered.</span>}</div></section></div>
  </>
}
