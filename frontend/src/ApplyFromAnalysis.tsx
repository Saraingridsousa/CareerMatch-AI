import React,{useRef,useState} from 'react';
import {BriefcaseBusiness,CheckCircle2,ArrowRight,LoaderCircle} from 'lucide-react';
import Notice from './Notice';
import {registerApplication,newId,changeTracker,AnalysisSummary} from './trackerStore';
import {changeRemoteTracker} from './remoteTracker';
import type {AuthState} from './AccountPanel';

export default function ApplyFromAnalysis({summary,auth,disabled,onBusy,onSaved}:{summary:AnalysisSummary;auth:AuthState|null;disabled:boolean;onBusy:(value:boolean)=>void;onSaved:()=>void}){
 const [expanded,setExpanded]=useState(false),[title,setTitle]=useState(''),[company,setCompany]=useState(''),[error,setError]=useState(''),[saving,setSaving]=useState(false);
 const lock=useRef(false),id=useRef<string|null>(null);
 async function save(e:React.FormEvent){
  e.preventDefault();
  if(lock.current||disabled||!auth||!title.trim())return;
  lock.current=true;setSaving(true);onBusy(true);setError('');
  try{
   const key=id.current??(id.current=newId()),now=new Date().toISOString();
   const change=(old:import('./trackerStore').TrackerData)=>registerApplication(old,title,company,summary,key,now);
   if(auth.account)await changeRemoteTracker(auth.account.id,change);
   else await changeTracker(change);
   onSaved();
  }catch(e){setError(e instanceof Error?e.message:'Não foi possível registrar a candidatura. Tente novamente.')}
  finally{lock.current=false;setSaving(false);onBusy(false)}
 }
 return <section className="panel apply-panel"><div className="apply-head"><span className="featureicon"><BriefcaseBusiness size={22}/></span><div><h2>Já enviou sua candidatura?</h2><p>Registre esta oportunidade em Minhas candidaturas e acompanhe as próximas etapas.</p></div>{!expanded&&<button className="primary" disabled={disabled||!auth} onClick={()=>setExpanded(true)}><CheckCircle2 size={17}/> Já me candidatei</button>}</div>
 {expanded&&<form className="apply-form" onSubmit={save}><div className="tracker-fields"><div><label htmlFor="apply-title">Cargo da vaga</label><input autoFocus className="field" id="apply-title" value={title} onChange={e=>setTitle(e.target.value)} maxLength={100} required disabled={saving} placeholder="Ex.: Analista de Dados Jr."/></div><div><label htmlFor="apply-company">Empresa (opcional)</label><input className="field" id="apply-company" value={company} onChange={e=>setCompany(e.target.value)} maxLength={100} disabled={saving} placeholder="Nome da empresa"/></div></div><p className="muted">Etapa: Candidaturas · {summary.score===null?'Sem índice calculado':summary.score+'% de cobertura textual'} · {auth?.account?'Salvo na sua conta':'Salvo neste navegador'}. Apenas título, empresa e resumo numérico serão registrados. Nenhuma candidatura será enviada à empresa por esta ação.</p>{error&&<Notice kind="error">{error}</Notice>}<div className="actions"><button type="button" className="secondary" disabled={saving} onClick={()=>setExpanded(false)}>Cancelar</button><button className="primary" disabled={disabled||saving||!title.trim()||!auth}>{saving?<LoaderCircle size={17} className="spin"/>:<CheckCircle2 size={17}/>} {saving?'Registrando...':'Registrar e abrir candidaturas'} <ArrowRight size={17}/></button></div></form>}
 {!auth&&!expanded&&<p className="muted">Aguardando verificação da sessão. Caso não carregue, atualize a página.</p>}
 </section>
}
