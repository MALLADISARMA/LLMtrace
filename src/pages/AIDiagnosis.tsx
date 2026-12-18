import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { dashboardService, getErrorMessage } from '../services/dashboardService'
import type { Diagnosis } from '../types'
import { Pagination } from '../components/Pagination'

const PAGE_SIZE=25
export function AIDiagnosisPage() {
  const navigate=useNavigate();const [items,setItems]=useState<Diagnosis[]>([]);const [page,setPage]=useState(1);const [total,setTotal]=useState(0);const [loading,setLoading]=useState(true);const [error,setError]=useState('')
  useEffect(()=>{let active=true;setLoading(true);dashboardService.getDiagnoses({page,page_size:PAGE_SIZE}).then(r=>{if(active){setItems(r.items);setTotal(r.total);setError('')}}).catch(e=>{if(active)setError(getErrorMessage(e,'Unable to load stored diagnoses'))}).finally(()=>{if(active)setLoading(false)});return()=>{active=false}},[page])
  return <><div className="page-title-row"><div><h2>Stored Diagnoses</h2><p>Manually stored diagnosis records; automated diagnosis generation is not implemented.</p></div><span className="badge warning">Storage only</span></div>
    {error?<section className="card card-body" role="alert">{error}</section>:loading?<section className="card card-body">Loading diagnosis records…</section>:<section className="card"><div className="table-wrap"><table><thead><tr><th>Diagnosis</th><th>Incident</th><th>Type</th><th>Created</th></tr></thead><tbody>{items.map(d=><tr key={d.id} className="clickable" onClick={()=>navigate('/diagnosis/'+d.id)}><td>{d.summary}</td><td>{d.incidentId}</td><td>{d.type}</td><td>{new Date(d.createdAt).toLocaleString()}</td></tr>)}</tbody></table></div>{items.length===0&&<div className="card-body muted">No diagnosis records are stored.</div>}<Pagination page={page} pageSize={PAGE_SIZE} total={total} onChange={setPage}/></section>}
  </>
}

export function DiagnosisDetail() {
  const {id}=useParams();const navigate=useNavigate();const [item,setItem]=useState<Diagnosis>();const [loading,setLoading]=useState(true);const [error,setError]=useState('')
  useEffect(()=>{if(!id)return;let active=true;dashboardService.getDiagnosis(id).then(d=>{if(active)setItem(d)}).catch(e=>{if(active)setError(getErrorMessage(e,'Unable to load diagnosis'))}).finally(()=>{if(active)setLoading(false)});return()=>{active=false}},[id])
  if(loading)return <section className="card card-body">Loading diagnosis…</section>
  if(error)return <section className="card card-body" role="alert">{error}</section>
  if(!item)return <section className="card card-body">Diagnosis not found.</section>
  return <><div className="page-title-row"><div><h2>Stored diagnosis</h2><p>{item.type} · {new Date(item.createdAt).toLocaleString()}</p></div><div style={{display:'flex',gap:8}}><button className="secondary-btn" onClick={()=>navigate('/incidents/'+item.incidentId)}>Open incident</button><button className="secondary-btn" onClick={()=>navigate('/diagnosis')}>Back</button></div></div><section className="card" style={{marginBottom:12}}><div className="card-header"><h3>Summary</h3></div><div className="card-body">{item.summary}</div></section><div className="detail-grid"><section className="card"><div className="card-header"><h3>Recommendations</h3></div><div className="card-body">{item.recommendations.length ? item.recommendations.map((r,index)=><pre className="code-block" key={index}>{typeof r==='string'?r:JSON.stringify(r,null,2)}</pre>) : 'No recommendations stored.'}</div></section><section className="card"><div className="card-header"><h3>Evidence</h3></div><div className="card-body">{item.evidence.length ? item.evidence.map((e,index)=><pre className="code-block" key={index}>{typeof e==='string'?e:JSON.stringify(e,null,2)}</pre>) : 'No evidence stored.'}</div></section></div><p className="muted">This record was retrieved from the diagnosis API. LLMTrace does not generate or verify its contents.</p></>
}
