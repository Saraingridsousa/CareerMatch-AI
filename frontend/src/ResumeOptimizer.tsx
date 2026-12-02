import RewritePanel from './RewritePanel';
import SaveRecord from './SaveRecord';
import React,{useState,useEffect,useRef} from 'react';
import {Download,FilePenLine,CheckCircle2,CircleAlert,ArrowRight} from 'lucide-react';

type Review={draft:string;score:number|null;note:string;checks:{id:string;label:string;detected:boolean;guidance:string}[];suggestions:{skill:string;status:string;weight:number;evidence:string[];caution:string[];guidance:string}[]};
const labels:Record<string,string>={mentioned:'Menção identificada',negative:'Negação',learning:'Em aprendizado',review:'Revisar',missing:'Sem menção'};
export default function ResumeOptimizer({cv,job,onMatch,accountId,publicDemo=true}:{cv:string;job:string;onMatch:()=>void;accountId?:string;publicDemo?:boolean}){
 const [review,setReview]=useState<Review|null>(null),[draft,setDraft]=useState(cv),[error,setError]=useState(''),[busy,setBusy]=useState(false);
 const [saveConsent,setSaveConsent]=useState(false);
 const abort=useRef<AbortController|null>(null);
 useEffect(()=>{setDraft(cv);setReview(null);setError('');setSaveConsent(false);setBusy(false);return()=>abort.current?.abort()},[cv,job]);
 async function run(){
  const controller=new AbortController();abort.current?.abort();abort.current=controller;setBusy(true);setError('');
  try{const response=await fetch('/api/optimize',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({cv:draft,job}),signal:controller.signal});
  if(!response.ok)throw new Error('Não foi possível revisar o currículo.');
  setReview(await response.json() as Review);
  }catch(e){if(!controller.signal.aborted)setError(e instanceof Error?e.message:'Erro na revisão.');}finally{if(!controller.signal.aborted)setBusy(false);}
 }
 function download(){const url=URL.createObjectURL(new Blob([draft],{type:'text/plain;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download='curriculo-revisado.txt';a.click();URL.revokeObjectURL(url);}
 return <section className="optimizer-page"><div className="kicker">03 / RESUME OPTIMIZER</div><h1>Seu currículo, suas conquistas.</h1><p>Revise a estrutura e destaque evidências reais para esta oportunidade. Nenhuma experiência é criada automaticamente.</p>
 {!cv.trim()||!job.trim()?<div className="panel empty"><FilePenLine size={36}/><h2>Adicione seu currículo e uma vaga</h2><button className="primary" onClick={onMatch}>Ir para análise <ArrowRight size={18}/></button></div>:<>
 <div className="panel"><h2>Editor de currículo</h2><label htmlFor="resume-draft">Texto editável — suas alterações não substituem o currículo original da análise.</label><textarea id="resume-draft" className="resume-editor" value={draft} maxLength={30000} disabled={busy} onChange={e=>{setDraft(e.target.value);setReview(null);setSaveConsent(false)}}/><div className="actions"><button className="secondary" disabled={busy} onClick={()=>{setDraft(cv);setReview(null);setError('')}}>Restaurar original</button><button className="primary" disabled={busy||!draft.trim()} onClick={run}>{busy?'Revisando...':'Revisar currículo'}</button><button className="secondary" disabled={!draft.trim()||busy} onClick={download}><Download size={16}/> Baixar TXT</button><button className="secondary" disabled={!draft.trim()||busy} onClick={()=>window.print()}>Imprimir / salvar PDF</button></div></div>
 {error&&<p role="alert" className="error">{error}</p>}
 {review&&<div className="optimizer-results" aria-live="polite"><div className="panel"><h2>Checklist de estrutura</h2><p className="muted">{review.note}</p><div className="review-checks">{review.checks.map(c=><div key={c.id}><span className={c.detected?'good':'warn'}>{c.detected?<CheckCircle2 size={19}/>:<CircleAlert size={19}/>}</span><div><strong>{c.label}</strong><p>{c.guidance}</p></div></div>)}</div></div><div className="panel"><h2>Recomendações para a vaga</h2><p>Cobertura do texto revisado: {review.score===null?'Não calculável':review.score+'%'}. Revise as sugestões sem alterar fatos.</p>{review.suggestions.length===0&&<p>Nenhuma competência do catálogo reconhecida na vaga.</p>}{review.suggestions.map(s=><details key={s.skill}><summary>{s.skill}<small>{s.weight===2?'Requisito':'Diferencial'} · {labels[s.status]||s.status}</small></summary><p>{s.guidance}</p>{s.evidence.map((e,i)=><p key={i}><b>Trecho original:</b> {e}</p>)}{s.caution.map((e,i)=><p className="caution" key={i}>{e}</p>)}</details>)}</div></div>}
 {review&&<RewritePanel rows={review.suggestions} accountId={accountId}/>}
 {accountId&&!publicDemo&&draft.trim()&&<div className="panel"><h2>Salvar versão revisada</h2><label className="consent-check"><input type="checkbox" checked={saveConsent} onChange={e=>setSaveConsent(e.target.checked)}/> Quero armazenar o texto integral desta versão no banco da conta.</label>{saveConsent&&<SaveRecord accountId={accountId} payload={{kind:'resume',text:draft,consent:true}} label="Nome da versão revisada"/>}</div>}
 <div className="print-resume"><div>{draft}</div></div>
 </>}</section>
}
