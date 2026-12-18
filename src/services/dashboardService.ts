import axios from 'axios'
import type { Application, Diagnosis, EventEntry, Incident, LogEntry, TestRun, Trace, TraceSpan } from '../types'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api/v1',
  timeout: 15000,
})

export interface Page<T> { items: T[]; total: number; page: number; page_size: number }
export interface DashboardPage<T> { items: T[]; total: number; page: number; pageSize: number }
export interface ApplicationInput {
  name: string
  description?: string
  framework?: string
  environment: Application['environment']
}
export interface MetricsSummary {
  total_applications: number
  total_requests: number
  total_traces: number
  successful_requests: number
  average_latency_ms: number
  total_errors: number
  error_rate: number
  total_tokens: number
  prompt_tokens: number
  completion_tokens: number
  estimated_cost: number
  estimated_cost_is_submitted: boolean
  bucket: 'hour' | 'day'
  request_trends: Array<{ time: string; requests: number; latency: number; errors: number; tokens: number; estimated_cost: number }>
}

type Params = Record<string, string | number | undefined>

export const dashboardService = {
  async getApplications(params: Params = {}): Promise<DashboardPage<Application>> {
    const { data } = await api.get<Page<BackendApplication>>('/applications', { params })
    return mapPage(data, mapApplication)
  },
  async createApplication(input: ApplicationInput): Promise<Application> {
    const { data } = await api.post<BackendApplication>('/applications', input)
    return mapApplication(data)
  },
  async getApplication(id: string): Promise<Application> {
    const { data } = await api.get<BackendApplication>(`/applications/${id}`)
    return mapApplication(data)
  },
  async getTraces(params: Params = {}): Promise<DashboardPage<Trace>> {
    const { data } = await api.get<Page<BackendTrace>>('/traces', { params })
    return mapPage(data, mapTrace)
  },
  async getTrace(id: string): Promise<Trace> {
    const { data } = await api.get<BackendTrace>(`/traces/${id}`)
    return mapTrace(data)
  },
  async getTraceSpans(id: string): Promise<TraceSpan[]> {
    const { data } = await api.get<BackendSpan[]>(`/traces/${id}/spans`)
    return data.map(mapSpan)
  },
  async getApplicationTraces(applicationId: string, params: Params = {}): Promise<DashboardPage<Trace>> {
    const { data } = await api.get<Page<BackendTrace>>(`/applications/${applicationId}/traces`, { params })
    return mapPage(data, mapTrace)
  },
  async getLogs(params: Params = {}): Promise<DashboardPage<LogEntry>> {
    const { data } = await api.get<Page<BackendLog>>('/logs', { params })
    return mapPage(data, mapLog)
  },
  async getEvents(params: Params = {}): Promise<DashboardPage<EventEntry>> {
    const { data } = await api.get<Page<BackendEvent>>('/events', { params })
    return mapPage(data, mapEvent)
  },
  async getTestRuns(params: Params = {}): Promise<DashboardPage<TestRun>> {
    const { data } = await api.get<Page<BackendTestRun>>('/test-runs', { params })
    return mapPage(data, mapTestRun)
  },
  async getTestRun(id: string): Promise<TestRun> {
    const { data } = await api.get<BackendTestRun>(`/test-runs/${id}`)
    return mapTestRun(data)
  },
  async getIncidents(params: Params = {}): Promise<DashboardPage<Incident>> {
    const { data } = await api.get<Page<BackendIncident>>('/incidents', { params })
    return mapPage(data, mapIncident)
  },
  async getIncident(id: string): Promise<Incident> {
    const { data } = await api.get<BackendIncident>(`/incidents/${id}`)
    return mapIncident(data)
  },
  async createIncident(values: { application_id: string; title: string; description?: string; severity: 'low' | 'medium' | 'high' | 'critical' }): Promise<Incident> {
    const { data } = await api.post<BackendIncident>('/incidents', values)
    return mapIncident(data)
  },
  async updateIncident(id: string, values: { status?: 'investigating' | 'monitoring' | 'resolved' }): Promise<Incident> {
    const { data } = await api.patch<BackendIncident>(`/incidents/${id}`, values)
    return mapIncident(data)
  },
  async getDiagnoses(params: Params = {}): Promise<DashboardPage<Diagnosis>> {
    const { data } = await api.get<Page<BackendDiagnosis>>('/diagnoses', { params })
    return mapPage(data, mapDiagnosis)
  },
  async getDiagnosis(id: string): Promise<Diagnosis> {
    const { data } = await api.get<BackendDiagnosis>(`/diagnoses/${id}`)
    return mapDiagnosis(data)
  },
  async getMetricsSummary(params: Params = {}): Promise<MetricsSummary> {
    const { data } = await api.get<MetricsSummary>('/metrics/summary', { params })
    return data
  },
}

export function getErrorMessage(error: unknown, fallback: string): string {
  if (axios.isAxiosError<{ detail?: string }>(error)) return error.response?.data?.detail || error.message || fallback
  return error instanceof Error ? error.message : fallback
}

function mapPage<A, B>(page: Page<A>, mapper: (item: A) => B): DashboardPage<B> {
  return { items: page.items.map(mapper), total: page.total, page: page.page, pageSize: page.page_size }
}

interface BackendApplication {
  id: string; name: string; description?: string; environment: Application['environment']; framework?: string
  status: string; created_at: string; last_activity?: string; request_count: number; average_latency_ms: number; error_rate: number
}
interface BackendTrace {
  id: string; application_id: string; application_name?: string; trace_id: string; name: string; status: Trace['status']
  start_time: string; end_time?: string; duration?: number; model_name?: string; prompt_tokens: number; completion_tokens: number
  total_tokens?: number; estimated_cost?: number
}
interface BackendSpan {
  id: string; parent_span_id?: string; name: string; span_type: string; status: Trace['status']; start_time: string
  end_time?: string; duration?: number; input_data?: Record<string, unknown>; output_data?: Record<string, unknown>
}
interface BackendLog {
  id: string; application_id: string; application_name?: string; trace_id?: string; log_level: LogEntry['level']
  timestamp: string; message: string; metadata?: Record<string, unknown>
}
interface BackendEvent {
  id: string; application_id: string; application_name?: string; trace_id?: string; event_type: string
  message: string; severity: EventEntry['severity']; timestamp: string; metadata?: Record<string, unknown>
}
interface BackendTestRun {
  id: string; application_id: string; application_name?: string; name: string; status: TestRun['status']; total_tests: number; passed_tests: number
  failed_tests: number; start_time: string; completion_time?: string; summary: Record<string, unknown>
}
interface BackendIncident {
  id: string; application_id: string; application_name?: string; trace_id?: string; title: string
  severity: 'low' | 'medium' | 'high' | 'critical'; status: 'investigating' | 'monitoring' | 'resolved'
  created_at: string; resolved_at?: string; description?: string; incident_type: string
}
interface BackendDiagnosis {
  id: string; incident_id: string; diagnosis_type: string; summary: string; recommendations: unknown[]; evidence: unknown[]; created_at: string
}

function mapApplication(a: BackendApplication): Application {
  return {
    id: a.id, name: a.name, environment: a.environment, framework: a.framework || 'Unknown', model: '',
    requests: a.request_count, latency: a.average_latency_ms, errorRate: a.error_rate,
    health: a.status === 'active' ? 'Healthy' : 'Degraded', lastActivity: a.last_activity || null,
  }
}
function mapTrace(t: BackendTrace): Trace {
  return {
    id: t.id, name: t.name, externalId: t.trace_id, applicationId: t.application_id,
    application: t.application_name || t.application_id, model: t.model_name || 'Unknown', status: t.status,
    latency: t.duration ?? 0, inputTokens: t.prompt_tokens, outputTokens: t.completion_tokens,
    timestamp: t.start_time, input: '', output: '',
  }
}
function mapSpan(s: BackendSpan): TraceSpan {
  return { id: s.id, parentSpanId: s.parent_span_id, name: s.name, spanType: s.span_type, status: s.status,
    startTime: s.start_time, endTime: s.end_time, duration: s.duration ?? 0, inputData: s.input_data, outputData: s.output_data }
}
function mapLog(l: BackendLog): LogEntry {
  return { id: l.id, timestamp: l.timestamp, level: l.log_level, applicationId: l.application_id,
    application: l.application_name || l.application_id, traceId: l.trace_id || '', message: l.message, metadata: l.metadata || {} }
}
function mapEvent(e: BackendEvent): EventEntry {
  return { id: e.id, timestamp: e.timestamp, severity: e.severity, type: e.event_type, applicationId: e.application_id,
    application: e.application_name || e.application_id, traceId: e.trace_id, message: e.message, metadata: e.metadata || {} }
}
function mapTestRun(r: BackendTestRun): TestRun {
  return { id: r.id, name: r.name, applicationId: r.application_id, application: r.application_name || r.application_id, model: '', type: 'Stored test run',
    status: r.status, duration: r.completion_time ? new Date(r.completion_time).getTime() - new Date(r.start_time).getTime() : 0,
    timestamp: r.start_time, passed: r.passed_tests, failed: r.failed_tests, total: r.total_tests, summary: r.summary }
}
function mapIncident(i: BackendIncident): Incident {
  const severity = ({ critical: 'Critical', high: 'High', medium: 'Medium', low: 'Low' } as const)[i.severity]
  const status = ({ investigating: 'Investigating', monitoring: 'Monitoring', resolved: 'Resolved' } as const)[i.status]
  return { id: i.id, title: i.title, severity, applicationId: i.application_id, application: i.application_name || i.application_id,
    traceId: i.trace_id, detectedAt: i.created_at, resolvedAt: i.resolved_at, status, description: i.description || '', type: i.incident_type }
}
function mapDiagnosis(d: BackendDiagnosis): Diagnosis {
  return { id: d.id, incidentId: d.incident_id, type: d.diagnosis_type, summary: d.summary,
    recommendations: d.recommendations, evidence: d.evidence, createdAt: d.created_at }
}
