import type { TraceSpan } from '../types'

const statusColor: Record<TraceSpan['status'], string> = { success: '#55c89a', error: '#ef7d86', running: '#e9b65b' }

export function TraceWaterfall({ spans }: { spans: TraceSpan[] }) {
  if (!spans.length) return <p className="muted">No spans were recorded for this trace.</p>
  const startOf = (span: TraceSpan) => new Date(span.startTime).getTime()
  const endOf = (span: TraceSpan) => span.endTime ? new Date(span.endTime).getTime() : startOf(span) + span.duration
  const start = Math.min(...spans.map(startOf))
  const end = Math.max(start + 1, ...spans.map(endOf))
  const elapsed = end - start
  const byId = new Map(spans.map(span => [span.id, span]))
  const depthOf = (span: TraceSpan) => {
    let depth = 0
    let parent = span.parentSpanId ? byId.get(span.parentSpanId) : undefined
    const seen = new Set([span.id])
    while (parent && !seen.has(parent.id)) {
      seen.add(parent.id)
      depth += 1
      parent = parent.parentSpanId ? byId.get(parent.parentSpanId) : undefined
    }
    return Math.min(depth, 5)
  }
  const rows = [...spans].sort((a, b) => startOf(a) - startOf(b) || a.id.localeCompare(b.id))
  return <div className="trace-waterfall">
    <div className="waterfall-scale"><span>0 ms</span><span>{Math.round(elapsed / 2)} ms</span><span>{Math.round(elapsed)} ms</span></div>
    {rows.map(span => {
      const left = Math.max(0, ((startOf(span) - start) / elapsed) * 100)
      const width = Math.max(1.2, (Math.max(0, endOf(span) - startOf(span) ) / elapsed) * 100)
      return <div className="waterfall-row" key={span.id}>
        <div className="waterfall-label" style={{ paddingLeft: 10 + depthOf(span) * 16 }}>
          <span className="status-dot" style={{ background: statusColor[span.status] }}/>
          <strong>{span.name}</strong><span className="muted">{span.spanType}</span>
        </div>
        <div className="waterfall-track" aria-label={`${span.name}, ${span.duration} milliseconds, ${span.status}`}>
          <div className="waterfall-bar" style={{ left: `${left}%`, width: `${width}%`, background: statusColor[span.status] }} title={`${span.name}: ${span.duration} ms · ${span.status}`}/>
        </div>
        <div className="waterfall-duration">{span.duration} ms</div>
      </div>
    })}
  </div>
}
