import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { dashboardService, getErrorMessage } from '../services/dashboardService'
import type { TestRun } from '../types'
import { Pagination } from '../components/Pagination'

const PAGE_SIZE = 25
export function TestRunsPage() {
  const navigate=useNavigate()
  const [runs,setRuns]=useState<TestRun[]>([])
  const [status,setStatus]=useState('')
  const [page,setPage]=useState(1)
  const [total,setTotal]=useState(0)
  const [loading,setLoading]=useState(true)
  const [error,setError]=useState('')
  useEffect(()=>{let active=true;setLoading(true);dashboardService.getTestRuns({page,page_size:PAGE_SIZE,status:status||undefined}).then(r=>{if(active){setRuns(r.items);setTotal(r.total);setError('')}}).catch(e=>{if(active)setError(getErrorMessage(e,'Unable to load test runs'))}).finally(()=>{if(active)setLoading(false)});return()=>{active=false}},[page,status])
  return <><div className="page-title-row"><div><h2>Test Runs</h2><p>Stored test-run records; execution and evaluation are not implemented</p></div></div><div className="toolbar"><label className="field"><select value={status} onChange={e=>{setPage(1);setStatus(e.target.value)}}><option value="">All statuses</option><option value="passed">Passed</option><option value="failed">Failed</option><option value="running">Running</option></select></label></div>
    {error?<section className="card card-body" role="alert">{error}<button className="secondary-btn" onClick={()=>window.location.reload()}>Retry</button></section>:loading?<section className="card card-body">Loading test runs…</section>:<section className="card"><div className="table-wrap"><table><thead><tr><th>Run</th><th>Application</th><th>Status</th><th>Passed</th><th>Failed</th><th>Total</th><th>Started</th></tr></thead><tbody>{runs.map(r=><tr className="clickable" key={r.id} onClick={()=>navigate('/test-runs/'+r.id)}><td>{r.name}</td><td>{r.application}</td><td>{r.status}</td><td>{r.passed}</td><td>{r.failed}</td><td>{r.total}</td><td>{new Date(r.timestamp).toLocaleString()}</td></tr>)}</tbody></table></div>{runs.length===0&&<div className="card-body muted">No test-run records yet.</div>}<Pagination page={page} pageSize={PAGE_SIZE} total={total} onChange={setPage}/></section>}
  </>
}

export function TestDetail() {
  const {id}=useParams();const navigate=useNavigate()
  const [run,setRun]=useState<TestRun>();const [loading,setLoading]=useState(true);const [error,setError]=useState('')
  useEffect(()=>{if(!id)return;let active=true;setLoading(true);dashboardService.getTestRun(id).then(r=>{if(active){setRun(r);setError('')}}).catch(e=>{if(active)setError(getErrorMessage(e,'Unable to load test run'))}).finally(()=>{if(active)setLoading(false)});return()=>{active=false}},[id])
  if(loading)return <section className="card card-body">Loading test run…</section>
  if(error)return <section className="card card-body" role="alert">{error}</section>
  if(!run)return <section className="card card-body">Test run not found.</section>
  return <><div className="page-title-row"><div><h2>{run.name}</h2><p>{run.application} · Stored record</p></div><button className="secondary-btn" onClick={()=>navigate('/test-runs')}>Back</button></div><div className="grid-3">{[['Status',run.status],['Passed',run.passed],['Failed',run.failed],['Total',run.total],['Duration',`${(run.duration/1000).toFixed(1)} s`],['Started',new Date(run.timestamp).toLocaleString()]].map(([k,v])=><section className="card kpi" key={String(k)}><div className="kpi-top">{k}</div><div className="kpi-value">{v}</div></section>)}</div><p className="muted">This record does not indicate that LLMTrace executed or evaluated a test suite.</p><section className="card"><div className="card-header"><h3>Stored summary</h3></div><div className="card-body"><pre className="code-block">{JSON.stringify(run.summary,null,2)}</pre></div></section></>
}
