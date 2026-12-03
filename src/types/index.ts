export type HealthStatus='Healthy'|'Degraded'|'Down'; export type TraceStatus='success'|'error'|'running'; export type LogLevel='INFO'|'WARN'|'ERROR'|'DEBUG'
export interface Application{id:string;name:string;environment:'Production'|'Staging'|'Development';framework:string;model:string;requests:number;latency:number;errorRate:number;health:HealthStatus;lastActivity:string}
export interface Trace{id:string;name?:string;externalId?:string;applicationId:string;application:string;model:string;status:TraceStatus;latency:number;inputTokens:number;outputTokens:number;timestamp:string;input:string;output:string;error?:string}
export interface TraceSpan{id:string;parentSpanId?:string;name:string;spanType:string;status:TraceStatus;startTime:string;duration:number;inputData?:Record<string,unknown>;outputData?:Record<string,unknown>}
export interface LogEntry{id:string;timestamp:string;level:LogLevel;applicationId:string;application:string;traceId:string;message:string}
export interface PipelineStage{name:string;latency:number;status:'success'|'error'|'running';detail:string}
export interface Pipeline{id:string;traceId:string;applicationId:string;name:string;status:'success'|'error'|'running';stages:PipelineStage[];documentsRetrieved:number;model:string}
export interface TestRun{id:string;name:string;applicationId:string;application:string;model:string;type:string;status:'passed'|'failed'|'running';duration:number;timestamp:string;passed:number;failed:number}
export interface Incident{id:string;title:string;severity:'Critical'|'High'|'Medium'|'Low';applicationId:string;application:string;detectedAt:string;status:'Investigating'|'Monitoring'|'Resolved';description:string}
export interface Diagnosis{id:string;title:string;severity:'Critical'|'High'|'Medium'|'Low';applicationId:string;application:string;traceIds:string[];createdAt:string;summary:string;rootCauses:string[];recommendations:string[]}
