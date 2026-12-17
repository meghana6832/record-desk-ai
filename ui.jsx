import React,{useState,useEffect,useRef} from 'react'
import {createRoot} from 'react-dom/client'
import '@fontsource-variable/inter/index.css'
import './style.css'
import {Inbox, BookOpen, ChartNoAxesColumn, CircleCheck, RefreshCcw, X, ArrowUp, BrainCircuit,
  ChevronLeft, ArrowLeftRight, Plus, Check, Copy, Sparkles, Database, Ellipsis, Send, MessageSquarePlus, UserRoundCheck, History, LoaderCircle} from 'lucide-react'
import {Avatar, List, Memory, Messages, Library, lastCustomer, usefulFixes} from './parts'

async function api(url,data){
  const response=await fetch('/api/'+url,data?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}:{})
  if(!response.ok){let error=await response.json(); throw Error(typeof error.detail==='string'?error.detail:'Please check the form and try again.')}
  return response.json()
}
function App(){
  const [desk,setDesk]=useState(null),[id,setId]=useState(null),[page,setPage]=useState('Inbox')
  const [modal,setModal]=useState(''),[enabled,setEnabled]=useState(true),[busy,setBusy]=useState(false)
  const [query,setQuery]=useState(''),[filter,setFilter]=useState(false),[drafts,setDrafts]=useState({})
  const [pair,setPair]=useState(null),[phone,setPhone]=useState('list'),[error,setError]=useState('')
  const [menu,setMenu]=useState(false),[copied,setCopied]=useState(false)
  const scroller=useRef(), dialog=useRef(), compose=useRef()
  const all=desk?.tickets,t=all?.find(a=>a.id===id)||all?.[0]
  useEffect(()=>{api('desk').then(d=>{setDesk(d);setFilter(!!d.tickets[0].fix)}).catch(e=>setError(e.message))},[])
  useEffect(()=>{
    const sync=async()=>{
      if(busy||modal||document.hidden)return
      try{const d=await api('desk');setDesk(old=>{
        if(!old)return d
        const same=JSON.stringify(old.providers)===JSON.stringify(d.providers)&&old.tickets.length===d.tickets.length&&old.tickets.every((t,i)=>d.tickets[i].id===t.id&&d.tickets[i].updated===t.updated)
        return same?old:d
      })}catch{}
    }
    const timer=setInterval(sync,5000);window.addEventListener('focus',sync)
    return ()=>{clearInterval(timer);window.removeEventListener('focus',sync)}
  },[busy,modal])
  useEffect(()=>{if(scroller.current)scroller.current.scrollTop=scroller.current.scrollHeight},[t,busy,page,phone])
  useEffect(()=>{if(modal)dialog.current?.showModal();else dialog.current?.close()},[modal])
  if(!desk)return <div className="empty">{error||'Loading conversations…'}{error&&<button onClick={()=>location.reload()}>Try again</button>}</div>
  const {topics,providers}=desk, first=t.name.split(' ')[0], draft=drafts[t.id]||''
  const setDraft=s=>setDrafts(x=>({...x,[t.id]:s}))
  const latest=t.messages.at(-1), waiting=latest.session===t.session&&latest.role==='customer'
  const trace=t.recall?.length?t.recall:null
  const summary=[t.name+' · #'+t.id,t.topic+' · '+t.mood,'Latest message: '+lastCustomer(t),
    'Failed steps: '+(t.failed.join(', ')||'None recorded'),'Recommended: '+(usefulFixes(t,all)[0]||topics[t.topic][2]),'Callback: '+(t.preference||'No preference'),'Sessions: '+t.session].join('\n')
  function select(a){setId(a.id);setFilter(!!a.fix);setPage('Inbox');setPhone('chat');setMenu(false)}
  function open(title){
    setError('');setCopied(false);setMenu(false);setModal(title)
    if(title==='Compare replies'){
      setPair(null);api('tickets/'+t.id+'/compare').then(setPair).catch(e=>setError(e.message))
    }
  }
  async function act(action,text='',extra={}){
    if(busy)return
    setBusy(true);setError('');setMenu(false)
    try{
      const a=action==='recall'?await api('tickets/'+t.id+'/recall',{}):await api(action==='create'?'tickets':'tickets/'+t.id,action==='create'?{...extra,memory:enabled}:{action,text,memory:enabled})
      setDesk(d=>({...d,tickets:[a,...d.tickets.filter(b=>b.id!==a.id)]}))
      if(action==='message'||action==='session')setDraft('')
      setModal(action==='recall'?'Memory sources':'');setQuery('');select(a)
    }catch(e){setError(e.message)}finally{setBusy(false)}
  }
  const submit=()=>draft.trim()&&act('message',draft.trim())
  const close=()=>{setModal('');setError('')}
  const toggle=()=>setEnabled(!enabled)
  return <>
    <header>
      <div className="brand"><img src="/logo.svg" alt=""/>RecordDesk<span>AI</span></div>
      <nav>{[[Inbox,'Inbox'],[BookOpen,'Resolutions'],[ChartNoAxesColumn,'Analytics']].map(([Icon,title])=>
        <button aria-current={page===title?'page':undefined} key={title} onClick={()=>{setPage(title);setPhone('list')}}><Icon size={18}/>{title}</button>)}</nav>
      <div className="profile"><button className="mode" onClick={()=>open('Workspace details')}><i/>{providers.hindsight?'Hindsight':'Local demo'}</button>
      <button className="user" aria-label="Workspace details" onClick={()=>open('Workspace details')}>AS</button></div>
    </header>
    {error&&!modal&&<div role="alert">{error}<button onClick={()=>setError('')}><X/></button></div>}
    {page!=='Inbox'?<Library all={all} select={select} stats={page==='Analytics'} trends={desk.issue_trends}/>:
    <main className={'show-'+phone}>
    <List {...{t,all,select,query,setQuery,filter,setFilter,open}}/>
    <article>
      <div className="chathead">
        <button className="mobile back icon" onClick={()=>setPhone('list')} aria-label="Back to conversations"><ChevronLeft/></button>
        <Avatar t={t} size={42}/>
        <div className="identity"><h3>{t.name}</h3><p>#{t.id} <span>·</span> {t.topic}</p></div>
        <button className="mobile icon purple" aria-label="Show memory" onClick={()=>setPhone('mem')}><BrainCircuit/></button>
        <button disabled={busy} className="outline resolve" onClick={()=>t.fix?act('reopen'):open('Resolve ticket')}>{t.fix?<RefreshCcw size={16}/>:<CircleCheck size={16}/>}{t.fix?'Reopen':'Resolve'}</button>
        <button className="icon" aria-label="Conversation actions" aria-expanded={menu} onClick={()=>setMenu(!menu)}><Ellipsis/></button>
        {menu&&<><div className="dismiss" onClick={()=>setMenu(false)}/><div className="dropdown">
          <button onClick={()=>open('Session history')}><History/>Session history</button>
          <button onClick={()=>open('Compare replies')}><ArrowLeftRight/>Compare replies</button>
          <button onClick={()=>open('Human handoff')}><UserRoundCheck/>Human handoff</button>
          <button onClick={()=>open('Memory sources')}><Database/>Memory sources</button></div></>}
      </div>
      <div ref={scroller} className="chat">
        <Messages {...{t,open}}/>
        {busy&&<div className="event"><LoaderCircle className="spin" size={16}/>Working…</div>}
      </div>
      <div className="compose">
      {t.fix?<div className="event"><CircleCheck size={16}/>Resolved · {t.fix}</div>:<>
        <div className="quick">
          <button disabled={busy||latest.session!==t.session} onClick={()=>act('session')}><MessageSquarePlus/>New session</button>
          {waiting?<button className="purple" disabled={busy} onClick={()=>act('reply')}><Sparkles/>Generate reply</button>:<button onClick={()=>open('Compare replies')}><ArrowLeftRight/>Compare replies</button>}
        </div>
        <div className="entry">
          <textarea ref={compose} aria-label="Customer message" placeholder={'Type a message as '+first+'…'} maxLength={1200} value={draft} onChange={e=>setDraft(e.target.value)} onKeyDown={e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.nativeEvent.isComposing){e.preventDefault();submit()}}}/>
          <button title="Send message" aria-label="Send message" className="send" disabled={busy||!draft.trim()} onClick={submit}><ArrowUp size={21}/></button>
        </div>
      </>}
      </div>
    </article>
    <Memory {...{enabled,toggle,open,t,all,topics,busy}} provider={providers.hindsight} recall={()=>act('recall')} close={()=>setPhone('chat')}/>
    </main>}
    <dialog ref={dialog} onCancel={close} onClick={e=>{if(e.target===dialog.current)close()}} className={modal==='Compare replies'?'wide':''}>
    <div className="dialogbody">
      <div className="line"><h2>{modal}</h2><button aria-label="Close" className="icon" onClick={close}><X size={20}/></button></div>
      {error&&<p className="warning">{error}</p>}
      {modal==='Conversations'&&<List {...{t,all,query,setQuery,filter,setFilter,open}} select={a=>{select(a);close()}}/>}
      {modal==='New ticket'&&<form onSubmit={e=>{e.preventDefault();act('create','',Object.fromEntries(new FormData(e.target)))}}>
        <label>Customer name<input required name="name" placeholder="Full name" maxLength={60}/></label>
        <label>Issue category<select name="topic" defaultValue="Auto-detect"><option value="Auto-detect">Auto-detect from complaint</option>{Object.keys(topics).map(k=><option key={k}>{k}</option>)}</select></label>
        <label>First message<textarea name="text" required maxLength={1200} placeholder="What’s going wrong?"/></label>
        <p>Use synthetic details only. Each new ticket has its own customer memory.</p><button disabled={busy} className="primary">{busy?'Preparing reply…':'Create ticket'}</button>
      </form>}
      {modal==='Session history'&&<Messages t={t} history open={open}/>}
      {modal==='Resolve ticket'&&<form onSubmit={e=>{e.preventDefault();act('resolve',new FormData(e.target).get('fix'))}}>
        <label>What fixed the issue?<select name="fix" required defaultValue=""><option disabled value="">Choose a verified fix</option>{topics[t.topic][1].map(x=><option key={x}>{x}</option>)}</select></label>
        <p>Only the issue category and selected fix will be suggested to other customers.</p>
        <button className="primary" disabled={busy}>Resolve and save fix</button></form>}
      {modal==='Human handoff'&&<><pre>{summary}</pre><p>This flags the ticket in this workspace. No external message is sent.</p><div className="actions">
        <button className="outline" onClick={async()=>{try{await navigator.clipboard.writeText(summary);setCopied(true)}catch{setError('Select the summary above to copy it manually.')}}}>{copied?<Check size={15}/>:<Copy size={15}/>}{copied?'Copied':'Copy summary'}</button>
        {!t.fix&&!t.handoff&&<button className="primary" disabled={busy} onClick={()=>act('handoff')}>Flag for support</button>}</div></>}
      {modal==='Compare replies'&&(pair?<><p>Local reply plans for the same customer message</p><blockquote>“{pair.question}”</blockquote>
        <div className="comparison">{['off','on'].map(key=><section key={key}><h4><BrainCircuit size={17}/>Memory {key}</h4><p>{pair[key]}</p></section>)}</div>
        {!!pair.learned?.length&&<div className="learned"><h4><BrainCircuit size={15}/>What memory added</h4><ul>{pair.learned.map(x=><li key={x}>{x}</li>)}</ul></div>}
        <p>Preview only. No messages are sent or saved.</p></>:!error&&'Comparing…')}
      {modal==='Workspace details'&&<><a href="http://127.0.0.1:8766/" target="_blank" rel="noopener">Open customer portal ↗</a><br/><br/><h4>Memory provider</h4><p>{providers.hindsight?'Hindsight configured · SQLite backup':'Local SQLite · Hindsight not configured'}</p>
        <h4>Reply provider</h4><p>{providers.groq?'Groq connected · an individual reply may use the safe local fallback':'Local support rules · Groq not configured'}</p>
        <p>Single-user demo with synthetic tickets. Memory off skips recall for the next reply. New messages still enter the ticket history.</p></>}
      {modal==='Memory sources'&&<><h4>Ticket #{t.id} · {t.session} session(s)</h4><p>{t.topic} · {t.mood}</p>
        {t.classification&&<p>Issue category: {t.classification.topic} · {t.classification.source} · {Math.round(t.classification.confidence*100)}% confidence</p>}
        <p>Failed checks: {t.failed.join(', ')||'None'}</p><p>Verified similar fixes: {usefulFixes(t,all).join(', ')||'None'}</p>
        <h4>Learned support context</h4>{t.support_memory?.length?t.support_memory.map((item,i)=><blockquote key={i}>{item}</blockquote>):<p>No additional device or environment details yet.</p>}
        {t.similar_cases?.length>0&&<p>Related tickets with matching issue details: {t.similar_cases.map(c=>'#'+c.id+' ('+c.status+')').join(', ')}</p>}
        <h4>{trace?'Retrieved by Hindsight':'Local ticket history'}</h4>
        {trace?trace.map((f,i)=><blockquote key={i}>{f}</blockquote>):<p>No Hindsight history retrieved yet. The initial inbox contains sample conversations.</p>}
        <button className="outline" onClick={()=>open('Session history')}>View session history</button></>}
    </div></dialog>
  </>
}
createRoot(document.getElementById('root')).render(<App/>)


