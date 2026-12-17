import React,{useState,useEffect,useRef} from 'react'
import {createRoot} from 'react-dom/client'
import {WifiOff,Gauge,ReceiptText,Router,ArrowLeftRight,Globe,ArrowRight,ArrowLeft,Send,Check,Plus,Headphones,MessagesSquare,ChevronRight,Wifi,LockKeyhole,RotateCcw,LoaderCircle} from 'lucide-react'
import '@fontsource-variable/inter/index.css'
import './customer.css'

const choices=[WifiOff,Gauge,ReceiptText,Router,ArrowLeftRight,Globe]
async function request(path='',body){
  const res=await fetch('/support'+path,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{})
  if(!res.ok)throw Error(res.status===409?'The ticket has changed. Refresh to see its latest status.':'Unable to process the request. Check the form and connection.')
  return res.json()
}
function Portal(){
  const [data,setData]=useState(null),[view,setView]=useState('new'),[error,setError]=useState(''),[busy,setBusy]=useState(false)
  const [name,setName]=useState(''),[topic,setTopic]=useState('Connection drops'),[text,setText]=useState(''),[reply,setReply]=useState('')
  const t=data?.tickets.find(a=>a.id===view), end=useRef(null)
  useEffect(()=>{
    let active=true
    async function sync(){
      if(document.hidden||busy)return
      try{const d=await request();if(active)setData(d)}
      catch{if(active)setError('Cannot reach support. Please refresh to reconnect.')}
    }
    sync()
    const timer=setInterval(sync,10000)
    window.addEventListener('focus',sync)
    return ()=>{active=false;clearInterval(timer);window.removeEventListener('focus',sync)}
  },[busy])
  useEffect(()=>{if(end.current)end.current.scrollTop=end.current.scrollHeight},[view,t?.messages.length,busy])
  function go(v){setView(v);setError('');setReply('')}
  async function act(action){
    if(busy)return
    setBusy(true);setError('')
    try{
      const a=action==='create'?await request('',{name,topic,text}):await request('/'+t.id,{action,text:action==='message'?reply:''})
      setData(d=>({...d,tickets:[a,...d.tickets.filter(b=>b.id!==a.id)]}))
      if(action==='create'){setText('');setName('')}
      go(a.id)
    }catch(e){setError(e.message)}finally{setBusy(false)}
  }
  const canSend=t&&t.status!=='Resolved'
  if(!data)return <main>{error||'Opening support…'}</main>
  return <>
    <header><div className="wrap top">
      <button className="brand" onClick={()=>go('new')}><img src="/logo.svg" alt=""/>RecordDesk <span>Support</span></button>
      <button disabled={busy} className="tickets" onClick={()=>go('list')}><MessagesSquare size={17}/>My tickets <b>{data.tickets.length}</b></button>
    </div></header>
    <main className="wrap">
    {error&&<p role="alert">{error}</p>}
    {view==='new'?<>
      <div className="intro">
        <div><span className="eyebrow"><Headphones size={15}/> Broadband support</span>
        <h1>How can we help?</h1>
        <p>Tell us what’s going wrong to get help right away.</p></div>
        <div className="signal"><div><Wifi size={43} strokeWidth={2.3}/></div></div>
      </div>
      <form className="card" onSubmit={e=>{e.preventDefault();act('create')}}>
        <label>Your name<input required maxLength={60} value={name} onChange={e=>setName(e.target.value)} placeholder="Enter your name" autoComplete="off"/></label>
        <fieldset><legend>What’s the issue?</legend><div className="options">{data.topics.map((a,i)=>{
          const Icon=choices[i]||Globe
          return <button type="button" key={a} aria-pressed={topic===a} onClick={()=>setTopic(a)}><Icon size={18}/>{a}{topic===a&&<Check className="check" size={15}/>}</button>
        })}</div></fieldset>
        <label>Describe the problem<textarea rows={3} required value={text} maxLength={1200} onChange={e=>setText(e.target.value)} placeholder="When did it start? What have you already tried?"/></label>
        <div className="bottom"><small><LockKeyhole size={15}/>Demo only. Use fictional details.{data.groq?' AI replies use Groq.':''}</small>
        <button className="primary" disabled={busy||!text.trim()||!name.trim()}>{busy?'Submitting…':'Submit complaint'}{busy?<LoaderCircle className="spin" size={17}/>:<ArrowRight size={17}/>}</button></div>
      </form>
    </>:view==='list'?<>
      <div className="split heading"><h1>My tickets</h1><button className="primary" onClick={()=>go('new')}><Plus size={17}/>New complaint</button></div>
      <p>Tickets from this browser profile. Use fictional data on a shared computer.</p>
      <section className="card">{!data.tickets.length?<div className="empty">No complaints yet. Select New complaint to get started.</div>:data.tickets.map(a=>
        <button key={a.id} className="row" onClick={()=>go(a.id)}><div><strong>#{a.id} · {a.topic}</strong><p>{a.messages[0].text}</p></div><span className="status">{a.status}</span><ChevronRight size={18}/></button>)}</section>
    </>:t?<section className="card thread">
      <div className="split"><button className="back" onClick={()=>go('list')} disabled={busy}><ArrowLeft size={16}/>My tickets</button><span className="status">{t.status}</span></div>
      <h2>{t.topic} <span>#{t.id}</span></h2>
      {t.callback&&<div className="callback" aria-live="polite">Preferred callback <strong>{t.callback}</strong><span>Preference only · No appointment booked</span></div>}
      <div className="history" ref={end} aria-live="polite">
      {t.messages.map((m,i)=><React.Fragment key={i}>{t.messages[i-1]?.session!==m.session&&<div className="date">Session {m.session}</div>}
      {m.role==='event'?<div className="date">{m.text}</div>:<div className={'msg '+m.role}>
      <small>{m.role==='customer'?'You':'RecordDesk assistant'} · {new Date(m.at*1000).toLocaleTimeString([],{hour:'2-digit',minute:'2-digit'})}</small>
      <div>{m.text}</div></div>}</React.Fragment>)}
      {t.session!==t.messages.at(-1).session&&<div className="date">Session {t.session} · Continue your complaint below</div>}
      {busy&&<div className="date">Working on your request…</div>}
      </div>
      {canSend?<><div className="tools">
        <button disabled={busy||t.session!==t.messages.at(-1).session} onClick={()=>act('session')}><RotateCcw size={15}/>New session</button>
        {t.status==='Open'&&<button disabled={busy} onClick={()=>act('handoff')}><Headphones size={15}/>Request human support</button>}
      </div><form className="write" onSubmit={e=>{e.preventDefault();act('message')}}><input aria-label="Reply" required maxLength={1200} placeholder="Write a reply…" value={reply} onChange={e=>setReply(e.target.value)}/><button className="primary" aria-label="Send reply" disabled={busy||!reply.trim()}><Send size={18}/></button></form></>:<button className="primary" onClick={()=>go('new')}>New complaint</button>}
      <small className="disclaimer">Local demo · {data.groq?'Groq enabled. ':''}No real technician will be dispatched.</small>
    </section>:<p>Ticket unavailable. Select My tickets to return.</p>}
    </main>
  </>
}
createRoot(document.getElementById('root')).render(<Portal/>)
