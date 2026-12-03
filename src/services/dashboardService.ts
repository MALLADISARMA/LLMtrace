import axios from 'axios'
import type {Application,Trace,TraceSpan,LogEntry,TestRun,Incident} from '../types'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api/v1',
  timeout: 15000,
})

export interface Page<T>{items:T[];total:number;page:number;page_size:number}

export const dashboardService={
  async getApplications(params:Record<string,string|number|undefined>={}){
    const {data}=await api.get<Page<BackendApplication>>('/applications',{params})
    return {items:data.items.map(mapApplication),total:data.total,page:data.page,pageSize:data.page_size}
  },
  async getTraces(params:Record<string,string|number|undefined>={}){
    const {data}=await api.get<Page<BackendTrace>>('/traces',{params})
    return {items:data.items.map(mapTrace),total:data.total,page:data.page,pageSize:data.page_size}
  },
  async getTrace(id:string){
    const {data}=await api.get<BackendTrace>(`/traces/${id}`)
    return mapTrace(data)
  },
  async getTraceSpans(id:string){
    const {data}=await api.get<BackendSpan[]>(`/traces/${id}/spans`)
    return data.map(mapSpan)
  },
  async getApplicationTraces(applicationId:string,params:Record<string,string|number|undefined>={}){
    const {data}=await api.get<Page<BackendTrace>>(`/applications/${applicationId}/traces`,{params})
    return {items:data.items.map(mapTrace),total:data.total,page:data.page,pageSize:data.page_size}
  },
  async getLogs(params:Record<string,string|number|undefined>={}){
    const {data}=await api.get<Page<BackendLog>>('/logs',{params})
    return {items:data.items.map(mapLog),total:data.total,page:data.page,pageSize:data.page_size}
  },
  async getTestRuns(params:Record<string,string|number|undefined>={}){
    const {data}=await api.get<Page<BackendTestRun>>('/test-runs',{params})
    return {items:data.items.map(mapTestRun),total:data.total,page:data.page,pageSize:data.page_size}
  },
  async getIncidents(params:Record<string,string|number|undefined>={}){
    const {data}=await api.get<Page<BackendIncident>>('/incidents',{params})
    return {items:data.items.map(mapIncident),total:data.total,page:data.page,pageSize:data.page_size}
  },
  async getMetricsSummary(params:Record<string,string|number|undefined>={}){
    const {data}=await api.get('/metrics/summary',{params})
    return data
  },
}

interface BackendApplication{id:string;name:string;environment:'Production'|'Staging'|'Development';framework?:string;status:string;created_at:string;request_count:number;average_latency_ms:number;error_rate:number}
interface BackendTrace{id:string;application_id:string;trace_id:string;name:string;status:'success'|'error'|'running';start_time:string;duration?:number;model_name?:string;prompt_tokens:number;completion_tokens:number}
interface BackendSpan{id:string;parent_span_id?:string;name:string;span_type:string;status:'success'|'error'|'running';start_time:string;duration?:number;input_data?:Record<string,unknown>;output_data?:Record<string,unknown>}
interface BackendLog{id:string;application_id:string;trace_id?:string;log_level:'DEBUG'|'INFO'|'WARN'|'ERROR';timestamp:string;message:string}
interface BackendTestRun{id:string;application_id:string;name:string;status:'passed'|'failed'|'running';total_tests:number;passed_tests:number;failed_tests:number;start_time:string;completion_time?:string}
interface BackendIncident{id:string;title:string;severity:'low'|'medium'|'high'|'critical';application_id:string;created_at:string;status:'investigating'|'monitoring'|'resolved';description?:string}

function mapApplication(a:BackendApplication):Application{
  return {id:a.id,name:a.name,environment:a.environment,framework:a.framework||'Unknown',model:'',requests:a.request_count,latency:a.average_latency_ms,errorRate:a.error_rate,health:a.status==='active'?'Healthy':'Degraded',lastActivity:a.created_at}
}
function mapTrace(t:BackendTrace):Trace{
  return {id:t.id,name:t.name,externalId:t.trace_id,applicationId:t.application_id,application:t.application_id,model:t.model_name||'Unknown',status:t.status,latency:t.duration||0,inputTokens:t.prompt_tokens,outputTokens:t.completion_tokens,timestamp:t.start_time,input:'',output:''}
}
function mapSpan(span:BackendSpan):TraceSpan{
  return {id:span.id,parentSpanId:span.parent_span_id,name:span.name,spanType:span.span_type,status:span.status,startTime:span.start_time,duration:span.duration||0,inputData:span.input_data,outputData:span.output_data}
}
function mapLog(l:BackendLog):LogEntry{
  return {id:l.id,timestamp:l.timestamp,level:l.log_level,applicationId:l.application_id,application:l.application_id,traceId:l.trace_id||'',message:l.message}
}
function mapTestRun(r:BackendTestRun):TestRun{
  return {id:r.id,name:r.name,applicationId:r.application_id,application:r.application_id,model:'',type:'Test suite',status:r.status,duration:r.completion_time?new Date(r.completion_time).getTime()-new Date(r.start_time).getTime():0,timestamp:r.start_time,passed:r.passed_tests,failed:r.failed_tests}
}
function mapIncident(i:BackendIncident):Incident{
  const severity=i.severity==='critical'?'Critical':i.severity==='high'?'High':i.severity==='medium'?'Medium':'Low'
  const status=i.status==='resolved'?'Resolved':i.status==='monitoring'?'Monitoring':'Investigating'
  return {id:i.id,title:i.title,severity,applicationId:i.application_id,application:i.application_id,detectedAt:i.created_at,status,description:i.description||''}
}
