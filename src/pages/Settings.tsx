import { useEffect, useState, type ReactNode } from 'react'

const compactKey='llmtrace.compact'
const workspaceKey='llmtrace.workspace'
function SettingsRow({title,children}:{title:string;children:ReactNode}){return <section className="settings-section"><div className="settings-label">{title}</div><div className="settings-control">{children}</div></section>}
export function SettingsPage() {
  const [compact,setCompact]=useState(()=>localStorage.getItem(compactKey)==='true')
  const [workspace,setWorkspace]=useState(()=>localStorage.getItem(workspaceKey)||'Personal workspace')
  useEffect(()=>{document.documentElement.classList.toggle('compact-mode',compact)},[compact])
  function toggleCompact(){setCompact(value=>{localStorage.setItem(compactKey,String(!value));return !value})}
  function saveWorkspace(value:string){setWorkspace(value);localStorage.setItem(workspaceKey,value)}
  return <div><div className="page-title-row"><div><h2>Settings</h2><p>Preferences stored in this browser</p></div></div><section className="card"><SettingsRow title="Workspace name"><div className="field" style={{maxWidth:320}}><input maxLength={80} value={workspace} onChange={e=>saveWorkspace(e.target.value)}/></div><p className="muted" style={{fontSize:11,marginTop:8}}>Local display preference only; no server workspace exists.</p></SettingsRow><SettingsRow title="Appearance"><div style={{display:'flex',alignItems:'center',justifyContent:'space-between',maxWidth:320}}><span style={{fontSize:12}}>Compact interface density</span><button aria-label="Toggle compact interface density" aria-pressed={compact} className={`switch ${compact?'on':''}`} onClick={toggleCompact}><span/></button></div></SettingsRow><SettingsRow title="About LLMTrace"><strong style={{fontSize:13}}>LLMTrace 1.0.0</strong><p className="muted" style={{fontSize:11,marginTop:6}}>Local-first observability prototype. No retention or trace-cache controls are available.</p></SettingsRow></section></div>
}
