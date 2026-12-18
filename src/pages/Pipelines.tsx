import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import { dashboardService, getErrorMessage } from '../services/dashboardService'
import type { Trace, TraceSpan } from '../types'
import { TraceWaterfall } from '../components/TraceWaterfall'
import { Pagination } from '../components/Pagination'

const PAGE_SIZE=25
export function PipelinesPage() {
  const navigate=useNavigate();const [traces,setTraces]=useState<Trace[]>([]);const [page,setPage]=useState(1);const [total,setTotal]=useState(0);const [loading,setLoading]=useState(true);const [error,setError]=useState('')
  useEffect(()=>{let active=true;setLoading(true);dashboardService.getTraces({page,page_size:PAGE_SIZE}).then(r=>{if(active){setTraces(r.items);setTotal(r.total);setError('')}}).catch(e=>{if(active)setError(getErrorMessage(e,'Unable to load trace-derived views'))}).finally(()=>{if(active)setLoading(false)});return()=>{active=false}},[page])
  return <><div className="page-title-row"><div><h2>Pipeline Views</h2><p>Execution stages derived from persisted trace spans. Traces without spans cannot show a pipeline.</p></div></div>
    {error?<section className="card card-body" role="alert">{error}</section>:loading?<section className="card card-body">Loading traces…</section>:<section className="card"><div className="table-wrap"><table><thead><tr><th>Trace</th><th>Application</th><th>Model</th><th>Status</th><th>Duration</th><th>Started</th></tr></thead><tbody>{traces.map(t=><tr className="clickable" key={t.id} onClick={()=>navigate('/pipelines/'+t.id)}><td>{t.name}<div className="muted mono" style={{fontSize:10}}>{t.externalId}</div></td><td>{t.application}</td><td>{t.model}</td><td>{t.status}</td><td>{t.latency} ms</td><td>{new Date(t.timestamp).toLocaleString()}</td></tr>)}</tbody></table></div>{traces.length===0&&<div className="card-body muted">No traces recorded.</div>}<Pagination page={page} pageSize={PAGE_SIZE} total={total} onChange={setPage}/></section>}
  </>
}

export function PipelineDetail() {
  const {id}=useParams();const navigate=useNavigate();const [trace,setTrace]=useState<Trace>();const [spans,setSpans]=useState<TraceSpan[]>([]);const [loading,setLoading]=useState(true);const [error,setError]=useState('')
  useEffect(()=>{if(!id)return;let active=true;Promise.all([dashboardService.getTrace(id),dashboardService.getTraceSpans(id)]).then(([t,s])=>{if(active){setTrace(t);setSpans(s)}}).catch(e=>{if(active)setError(getErrorMessage(e,'Unable to load trace spans'))}).finally(()=>{if(active)setLoading(false)});return()=>{active=false}},[id])
  if(loading)return <section className="card card-body">Loading execution spans…</section>
  if(error)return <section className="card card-body" role="alert">{error}</section>
  if(!trace)return <section className="card card-body">Trace not found.</section>
  return <><div className="page-title-row"><div><h2>{trace.name}</h2><p>{trace.application} · trace-derived view</p></div><button className="secondary-btn" onClick={()=>navigate('/pipelines')}><ArrowLeft size={13}/>Back</button></div><section className="card"><div className="card-header"><h3>Span execution</h3><span className="muted">{spans.length} persisted spans</span></div><div className="card-body">{spans.length?<TraceWaterfall spans={spans}/>:<p className="muted">This trace has no spans. LLMTrace does not infer or fabricate pipeline stages.</p>}</div></section></>
}
