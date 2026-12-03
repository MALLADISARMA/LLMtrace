import {useEffect,useState} from 'react'
import {Area,AreaChart,CartesianGrid,ResponsiveContainer,Tooltip,XAxis,YAxis} from 'recharts'
import {dashboardService} from '../services/dashboardService'

const tooltip={contentStyle:{background:'#101620',border:'1px solid #202a38',borderRadius:7,fontSize:11},labelStyle:{color:'#8d99aa'}}

export function MetricsPage(){const [app,setApp]=useState('All');const [summary,setSummary]=useState<any>(null);const [loading,setLoading]=useState(true);const [error,setError]=useState('')
useEffect(()=>{let active=true;dashboardService.getMetricsSummary().then(s=>{if(active)setSummary(s)}).catch(e=>{if(active)setError(e instanceof Error?e.message:'Unable to load metrics')}).finally(()=>{if(active)setLoading(false)});return()=>{active=false}},[])
if(error)return <section className="card card-body">Unable to load metrics: {error}</section>
if(loading)return <section className="card card-body">Loading metrics...</section>
return <><div className="page-title-row"><div><h2>Metrics</h2><p>Request throughput, latency, usage, and cost</p></div></div>
<div className="toolbar"><label className="field"><select value={app} onChange={e=>setApp(e.target.value)}><option>All</option></select></label></div>
<div className="kpi-grid">{[['Throughput',String(summary?.total_requests||0)+' requests'],['Average latency',Math.round(summary?.average_latency_ms||0)+' ms'],['Prompt tokens',String(summary?.prompt_tokens||0)],['Completion tokens',String(summary?.completion_tokens||0)],['Token usage',String(summary?.total_tokens||0)],['Cost','$'+Number(summary?.estimated_cost||0).toFixed(2)]].map(([k,v])=><section className="card kpi" key={k}><div className="kpi-top">{k}</div><div className="kpi-value">{v}</div></section>)}</div>
<section className="card"><div className="card-header"><h3>Request trend</h3></div><div style={{height:260,padding:12}}><ResponsiveContainer width="100%" height="100%"><AreaChart data={summary?.request_trends||[]}><CartesianGrid stroke="#202a38" strokeDasharray="3 3" vertical={false}/><XAxis dataKey="time" stroke="#667286" fontSize={10}/><YAxis stroke="#667286" fontSize={10}/><Tooltip {...tooltip}/><Area dataKey="requests" stroke="#8b7cf6" fill="#8b7cf6" fillOpacity={0.12}/></AreaChart></ResponsiveContainer></div></section></>}
