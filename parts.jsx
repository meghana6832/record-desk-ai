import React from 'react'
import {createAvatar} from '@dicebear/core'
import * as notionists from '@dicebear/notionists'
import {Search, Plus, Check, ChevronRight, X, History, Zap, ArrowUpRight, Frown, Smile, Meh,
  CircleX, BrainCircuit, Layers3, ArrowLeftRight, Inbox, UserRoundCheck, CircleCheck, BookOpen, Sparkles} from 'lucide-react'

const colors=['#cfdbfe','#ffdaab','#bbebda','#f8cce3','#e1d4ff','#ffceb9','#a8dfef']
const avatars={}
export function Avatar({t,size=40}) {
  let k=t.id
  if(!avatars[k]) avatars[k]=createAvatar(notionists,{seed:t.name,scale:122,translateY:6,gestureProbability:0,beardProbability:k===1042?100:0,glassesProbability:k%3===0?100:0}).toDataUri()
  return <img className="avatar" src={avatars[k]} alt="" width={size} height={size} style={{background:colors[(1042-k+700)%7]}}/>
}
export function clock(at){
  return new Date(at*1000).toLocaleTimeString('en-US',{hour:'numeric',minute:'2-digit'})
}
export function date(at){
  const d=new Date(at*1000)
  return d.toDateString()===new Date().toDateString()?'Today':d.toLocaleDateString('en-GB',{day:'numeric',month:'short'})
}
function ago(at){
  const minutes=Math.max(0,Math.floor((Date.now()/1000-at)/60))
  return minutes<1?'Now':minutes<60?minutes+'m':minutes<1440?Math.floor(minutes/60)+'h':date(at)
}
export const lastCustomer=t=>t.messages.findLast(m=>m.role==='customer').text
export const usefulFixes=(t,all)=>[...new Set(all.filter(a=>a.id!==t.id&&a.topic===t.topic&&a.fix).map(a=>a.fix))]
export function List({all,select,t,filter,setFilter,query,setQuery,open}){
  const rows=all.filter(a=>!!a.fix===filter&&[a.name,a.topic,'#'+a.id,lastCustomer(a)].join(' ').toLowerCase().includes(query.trim().toLowerCase()))
  return <aside className="list">
    <button className="expand icon" aria-label="Browse all conversations" onClick={()=>open('Conversations')}><Inbox/></button>
    <div className="listhead">
      <div className="line"><h2>Conversations</h2><button title="New ticket" aria-label="New ticket" className="icon square" onClick={()=>open('New ticket')}><Plus/></button></div>
      <label className="search"><Search size={17}/><input placeholder="Search conversations" aria-label="Search conversations" value={query} onChange={e=>setQuery(e.target.value)}/>{query&&<button className="icon" onClick={()=>setQuery('')} aria-label="Clear search"><X size={16}/></button>}</label>
      <div className="tabs">{['Open','Resolved'].map((l,i)=><button key={l} aria-pressed={filter===!!i} onClick={()=>setFilter(!!i)}>{l}<b>{all.filter(a=>!!a.fix===!!i).length}</b></button>)}</div>
    </div>
    <div className="rows">{rows.map(a=><button key={a.id} title={a.name} className={'ticket '+(a.id===t.id?'selected':'')} onClick={()=>select(a)}>
      <Avatar t={a} size={41}/><div className="details">
        <div className="line"><strong>{a.name}</strong><time>{ago(a.updated)}</time></div>
        <p>{lastCustomer(a)}</p><span className={'tag '+(a.handoff?'flagged':'')}>{a.handoff?'Handoff':a.topic}</span>
      </div>
    </button>)}
    {!rows.length&&<div className="empty"><Inbox/>No matching conversations</div>}</div>
  </aside>
}
function Orb(){
  return <svg aria-hidden="true" className="orb" viewBox="0 0 140 120">
    <defs><linearGradient id="strand" x1="0" y1="0" x2="1" y2="1">
      <stop stopColor="#b395ff"/><stop offset=".44" stopColor="#6431ec"/><stop offset=".68" stopColor="#8351f9"/><stop offset="1" stopColor="#84abff"/>
    </linearGradient></defs>
    <g fill="none" stroke="url(#strand)" strokeWidth=".85">{Array.from({length:46},(_,i)=>
      <ellipse key={i} cx="73" cy="60" rx={44+4*Math.sin(i*.28)} ry={20+7*Math.cos(i*.25)} transform={'rotate('+i*4+' 73 60)'} opacity=".87"/>)}</g>
    {[[18,32,2],[118,25,3],[125,76,2],[40,95,2.7],[89,8,1.7],[15,77,1.4]].map(([x,y,r])=><circle key={x} cx={x} cy={y} r={r} fill="#a287ff"/>)}
  </svg>
}
export function Memory({t,enabled,toggle,open,all,topics,close,recall,provider,busy}){
  const fixes=usefulFixes(t,all)
  const learned=(t.support_memory||[]).filter(f=>!f.startsWith('Already tried')&&!f.startsWith('Contact preference'))
  const Mood=t.mood==='Frustrated'?Frown:t.mood==='Positive'?Smile:Meh
  const next=t.fix|| (t.handoff?'Review the summary with a human agent.':fixes.length?'Ask a specialist to verify this past fix: '+fixes[0].toLowerCase()+'.':
    t.failed.length===2||t.mood==='Frustrated'?'Escalate for '+topics[t.topic][2]+'.':(topics[t.topic][0].find(x=>!t.failed.includes(x))||'Review the case')+'.')
  return <aside className="memory">
    <div className="line mtitle"><h2><BrainCircuit className="purple" size={22}/>AI Memory</h2>
    <button aria-label="Use memory" role="switch" aria-checked={enabled} className="switch" onClick={toggle}><span/></button>
    <button aria-label="Close memory" className="icon mobile" onClick={close}><X/></button></div>
    <div className="memscroll">
    <div className={'hero '+(!enabled?'off':'')}><Orb/><strong>Memory {enabled?'active':'off'}</strong>
      <span>{enabled?(t.memory_start?'Fresh memory · earlier context cleared':t.session+' session'+(t.session>1?'s':'')+' linked'):'History paused'}</span>
      <button onClick={()=>open('Session history')}>View history <ArrowUpRight size={14}/></button>
    </div>
    {!enabled?<p>Replies won’t use prior sessions or shared fixes. This ticket still saves new messages. Turn memory back on to recall them.</p>:<>
    <div className="facts">
    <section><div className="badge violet"><Layers3/></div><div><h4>Known issue</h4><p>{t.topic}</p></div></section>
    <section><div className="badge red"><CircleX/></div><div><h4>Failed steps</h4>
      {t.failed.length?t.failed.map(f=><p key={f} className="failed"><X size={14}/>{f}</p>):<p>None recorded</p>}</div></section>
    <section><div className="badge amber"><Mood/></div><div><h4>Customer sentiment</h4><span className={'pill '+t.mood}>{t.mood}</span></div></section>
    </div>
    <section className="learned"><h4><BrainCircuit size={15}/>Learned support context</h4>
      {learned.length?<ul>{learned.map(item=><li key={item}>{item}</li>)}</ul>:<p>Details like affected devices, rooms, and repeat timing will appear here as the conversation teaches the agent.</p>}
    </section>
    {t.preference&&<div className="preference"><strong>Contact preference · {t.preference}</strong><small>{t.preference_recalled?"Hindsight verified":"Ticket history"} · Message {t.preference_turn}</small></div>}
    {!!t.similar_cases?.length&&<div className="pattern"><strong>{t.similar_cases.length} related ticket{t.similar_cases.length===1?'':'s'}</strong><p>Similar issue details found in {t.similar_cases.map(c=>'#'+c.id).join(', ')}. Names and unrelated messages stay out of this match.</p><button onClick={()=>open('Memory sources')}>Inspect match evidence</button></div>}
    {!!t.recall?.length&&<button className="outline full" onClick={()=>open('Memory sources')}><BrainCircuit size={16}/>View recalled history <ChevronRight size={15}/></button>}
    <div className="next"><h4><Zap size={16}/>{t.fix?'Verified resolution':fixes.length?'Similar case found':'Recommended action'}</h4><p>{next}</p>
      {!t.fix&&<button onClick={()=>open('Human handoff')}><UserRoundCheck size={16}/>{t.handoff?'View handoff':'Prepare handoff'}</button>}
    </div></>}
    {provider&&enabled&&<button disabled={busy} className="textlink" onClick={recall}><BrainCircuit size={16}/>{busy?'Working…':'Recall with Hindsight'}</button>}
    </div>
  </aside>
}
export function Messages({t,history=false,open}){
  const list=t.messages.filter(m=>history||m.session===t.session)
  if(!list.length)return <div className="empty"><History/>Session {t.session} started<p>Send a customer message to test recall.</p></div>
  return list.map((m,i)=>{
    const ai=m.role==='agent',prev=list[i-1]
    return <React.Fragment key={i}>
      {(!prev||prev.session!==m.session||date(prev.at)!==date(m.at))&&<div className="sep"><span>{date(m.at)} · Session {m.session}</span></div>}
      {m.role==='event'?<div className="event"><CircleCheck size={16}/>{m.text}</div>:
      <div className={'message '+(ai?'ai':'')}>
        {ai?<img className="bot" src="/logo.svg" alt="RecordDesk AI"/>:<Avatar t={t} size={32}/>}
        <div className="packet"><div className="bubble">{m.text}</div>
        <div className="stamp"><time>{clock(m.at)}</time>{ai&&m.model&&m.model!=="Example"&&<small>{m.model}</small>}{ai&&m.memory&&<button onClick={()=>open('Memory sources')}><Sparkles size={12}/>{m.facts?.length?'Hindsight · '+m.facts.length+' recalled':'Memory used'}</button>}{ai&&m.memory===false&&<small>Memory off</small>}</div></div>
      </div>}
      {m.warnings?.map(w=><p className="warning" key={w}>{w}</p>)}
    </React.Fragment>
  })
}
export function Library({all,select,stats,trends=[]}){
  const resolved=all.filter(a=>a.fix)
  const statsData=[['Total tickets',all.length],['Resolved',resolved.length],['Repeat sessions', all.reduce((v,a)=>v+a.session-1,0)],['Failed steps logged',all.reduce((v,a)=>v+a.failed.length,0)]]
  return <div className="library"><h1>{stats?'Analytics':'Resolution library'}</h1><p>{stats?'Live totals from this workspace.':'Only the category and verified fix are shared with other tickets.'}</p>
    {stats&&<div className="metrics">{statsData.map(([label,v])=><div key={label}>{label}<strong>{v}</strong></div>)}</div>}
    {stats&&<><h3>Repeat issue patterns</h3><div className="trendgrid">{trends.map(row=><div key={row.topic}><strong>{row.topic}</strong><span>{row.total} ticket{row.total===1?'':'s'} · {row.open} open · {row.handoff} handoff · {row.resolved} resolved</span></div>)}{!trends.length&&<p>No issue patterns yet.</p>}</div></>}
    <h3>{stats?'Ticket activity':'Verified fixes'}</h3>
    {(stats?all:resolved).map(a=><button className="librow" key={a.id} onClick={()=>select(a)}>{stats?<Avatar t={a}/>:<BookOpen className="purple"/>}
      <div><strong>{stats?a.name:a.topic}</strong><p>{stats?a.topic+' · '+(a.fix?'Resolved':a.handoff?'Handoff':'Open'):a.fix}</p></div>
      {stats&&<span>{a.session} session{a.session===1?'':'s'}</span>}<ChevronRight size={17}/></button>)}
    {!stats&&!resolved.length&&<p>No verified fixes yet.</p>}
  </div>
}
