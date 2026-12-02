import React from 'react';
import type {RecordItem} from './libraryClient';
import {stages,TrackerData} from './trackerStore';
const labels={saved:'Salvas',applied:'Candidaturas',interview:'Entrevistas',offer:'Propostas',closed:'Encerradas'};
export default function DashboardInsights({records,tracker}:{records:RecordItem[];tracker:TrackerData}){
 const recent=records.filter(r=>r.payload.kind==='analysis').slice(0,8).reverse();
 const gaps=new Map<string,{missing:number;required:number}>();
 records.forEach(r=>{if(r.payload.kind==='analysis')r.payload.skills.forEach(s=>{if(s.status!=='mentioned'){const count=gaps.get(s.skill)||{missing:0,required:0};gaps.set(s.skill,{missing:count.missing+1,required:count.required+(s.weight===2?1:0)})}})});
 const priorities=[...gaps].sort((a,b)=>b[1].required-a[1].required||b[1].missing-a[1].missing||a[0].localeCompare(b[0])).slice(0,5);
 const max=Math.max(1,...stages.map(s=>tracker.vacancies.filter(v=>v.stage===s).length));
 return <div className="insights-grid">
 <div className="panel"><div className="kicker">ANÁLISES RECENTES</div><h2>Cobertura por oportunidade</h2><p className="muted">Últimos 8 registros, na ordem de salvamento. Vagas diferentes não são comparáveis como evolução de proficiência.</p>{recent.length?<div className="insight-bars">{recent.map(r=>{const score=r.payload.kind==='analysis'?r.payload.score:null;return <div key={r.id} className="insight-row"><div><span>{r.title}</span><strong>{score==null?'N/A':score+'%'}</strong></div>{score!=null&&<progress max={100} value={score} aria-label={'Cobertura de '+r.title}/>}</div>})}</div>:<div className="insight-empty">Salve análises detalhadas para visualizar a cobertura.</div>}</div>
 <div className="panel"><div className="kicker">DESENVOLVIMENTO</div><h2>Competências a revisar</h2><p className="muted">Ordenadas por frequência como requisito não coberto; não indicam nível de domínio.</p>{priorities.length?<div className="insight-bars">{priorities.map(([skill,count])=><div key={skill} className="insight-row"><div><span>{skill}</span><strong>{count.missing} {count.missing===1?'análise':'análises'}</strong></div><progress max={Math.max(1,records.filter(r=>r.payload.kind==='analysis').length)} value={count.missing} aria-label={'Análises com lacuna em '+skill}/><small>{count.required} como requisito</small></div>)}</div>:<div className="insight-empty">Nenhuma lacuna registrada nas análises salvas.</div>}</div>
 <div className="panel insight-wide"><div className="kicker">CAREER TRACKER</div><h2>Distribuição das candidaturas</h2><div className="stage-distribution">{stages.map(s=>{const n=tracker.vacancies.filter(v=>v.stage===s).length;return <div key={s} className="stage-stat"><div className="stage-column"><span style={{height:(n/max*100)+'%'}}/></div><strong>{n}</strong><small>{labels[s]}</small></div>})}</div><p className="muted">Quantidade de oportunidades em cada etapa do Kanban.</p></div>
 </div>
}
