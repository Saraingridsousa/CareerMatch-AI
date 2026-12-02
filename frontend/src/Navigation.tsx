import React from 'react';
import pkg from '../package.json';
import {Sparkles,LayoutDashboard,Target,Map,ScanText,MessagesSquare,BriefcaseBusiness,BookOpen,UserRound,ShieldCheck,ChevronRight} from 'lucide-react';
export const navGroups=[
 {label:'INÍCIO',items:[{id:'home',label:'Visão geral',Icon:LayoutDashboard}]},
 {label:'INTELIGÊNCIA DE CARREIRA',items:[{id:'match',label:'Analisar oportunidade',Icon:Target},{id:'optimizer',label:'Otimizar currículo',Icon:ScanText},{id:'analytics',label:'Comparar vagas',Icon:LayoutDashboard}]},
 {label:'DESENVOLVIMENTO',items:[{id:'roadmap',label:'Plano de carreira',Icon:Map},{id:'coach',label:'Coach de carreira',Icon:Sparkles},{id:'interview',label:'Simular entrevista',Icon:MessagesSquare}]},
 {label:'MEU ESPAÇO',items:[{id:'tracker',label:'Minhas candidaturas',Icon:BriefcaseBusiness},{id:'library',label:'Minha biblioteca',Icon:BookOpen},{id:'account',label:'Minha conta',Icon:UserRound}]}
] as const;
export type Page=typeof navGroups[number]['items'][number]['id']|'dashboard-preview';
export default function Navigation({page,menu,busy,onNav}:{page:Page;menu:boolean;busy:boolean;onNav:(p:Page)=>void}){
 return <aside id="workspace-navigation" className={menu?'sidebar open':'sidebar'}><button className="brand" disabled={busy} onClick={()=>onNav('home')}><span className="logo"><Sparkles size={23}/></span><span>career<span className="accent">match.</span><small>CAREER INTELLIGENCE</small></span></button><nav aria-label="Navegação principal">{navGroups.map(group=><div className="nav-group" key={group.label}><div className="navlabel">{group.label}</div>{group.items.map(({id,label,Icon})=><button key={id} className={'nav '+(page===id?'active':'')} disabled={busy} aria-current={page===id?'page':undefined} onClick={()=>onNav(id)}><Icon size={18}/><span>{label}</span>{page===id&&<ChevronRight size={14}/>}</button>)}</div>)}</nav><div className="sidebottom"><div className="privacy"><ShieldCheck size={19}/><strong>Seu perfil, suas escolhas.</strong><p>Ferramenta de apoio ao candidato. Use dados fictícios na demonstração.</p></div><span className="version">CAREERMATCH / V{pkg.version.toUpperCase().replace('-',' ')}</span></div></aside>
}
