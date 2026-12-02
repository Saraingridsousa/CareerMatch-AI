import React,{useState} from 'react';
import {UserRound,ShieldCheck,LogOut,Trash2,CheckCircle2,BriefcaseBusiness,BookOpen,ArrowRight,Download} from 'lucide-react';

export type Account={id:string;name:string;email:string};
export type AuthState={configured:boolean;account:Account|null;pilot?:boolean;pilot_features?:boolean};
export default function AccountPanel({auth,onGuest}:{auth:AuthState|null;onGuest:()=>void}){
 const [busy,setBusy]=useState(false),[error,setError]=useState(''),[message,setMessage]=useState('');
 async function exportData(){
  if(!auth?.account||busy||!window.confirm('Baixar um arquivo com seus registros da conta? Ele pode conter informações pessoais e deve ser guardado em local seguro.'))return;
  setBusy(true);setError('');setMessage('');
  try{const response=await fetch('/api/auth/export',{cache:'no-store',headers:{'X-CareerMatch-Account':auth.account.id}});
   if(!response.ok)throw Error('Não foi possível exportar. Confira sua sessão e tente novamente.');
   const data=await response.json();const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));const link=document.createElement('a');link.href=url;link.download='careermatch-conta.json';link.click();URL.revokeObjectURL(url);setMessage('Arquivo de dados da conta gerado.');
  }catch(e){setError(e instanceof Error?e.message:'Erro na exportação.')}finally{setBusy(false)}
 }
 async function change(remove:boolean){
  if(remove&&!window.confirm('Excluir sua conta CareerMatch e todos os registros sincronizados, incluindo a biblioteca? Esta ação não exclui sua conta Google.'))return;
  setBusy(true);setError('');
  try{const r=await fetch(remove?'/api/auth/account':'/api/auth/logout',{method:remove?'DELETE':'POST',headers:{'X-CareerMatch-Action':'1','X-CareerMatch-Account':auth?.account?.id||''}});
   if(!r.ok)throw new Error('Não foi possível concluir. Atualize a página e tente novamente.');
   window.location.replace('/');
  }catch(e){setError(e instanceof Error?e.message:'Erro na conta.');setBusy(false)}
 }
 return <section className="account-page"><div className="kicker">08 / MY ACCOUNT</div><h1>Sua conta CareerMatch.</h1><p>Entre para sincronizar candidaturas e resumos de análises. Continue como visitante se preferir.</p>
 <div className="account-layout"><div className="panel account-panel"><span className="account-avatar">{auth?.account?auth.account.name.slice(0,1).toUpperCase():<UserRound size={26}/>}</span>{auth?.account?<><h2>{auth.account.name}</h2><p>{auth.account.email}</p><span className="account-verified"><CheckCircle2 size={15}/> E-mail verificado pelo Google</span><p>Seu perfil é vinculado à identidade verificada do Google. Os registros sincronizados ficam associados à sua conta CareerMatch.</p><div className="actions"><button className="secondary" disabled={busy} onClick={()=>change(false)}><LogOut size={17}/> Sair da conta</button><button className="secondary" disabled={busy} onClick={exportData}><Download size={17}/> Exportar dados da conta</button><button className="secondary" disabled={busy} onClick={()=>change(true)}><Trash2 size={17}/> Excluir conta CareerMatch</button></div></>:<><h2>Entre ou crie sua conta</h2><p>No primeiro acesso, criamos seu perfil usando apenas o identificador Google, nome e e-mail verificado. Não acessamos Gmail, Drive ou sua senha. Este é um ambiente demonstrativo: use dados fictícios nas análises e nos registros. Você pode exportar e excluir sua conta e seus registros em Minha conta.</p><div className="actions"><button className="google-login" disabled={!auth?.configured||busy} onClick={()=>window.location.assign('/api/auth/google')}><span className="google-mark" aria-hidden="true">G</span> Continuar com Google</button><button className="secondary" onClick={onGuest}>Continuar como visitante <ArrowRight size={16}/></button></div>{auth?.pilot&&<p className="muted">Piloto restrito: apenas contas previamente autorizadas podem entrar.</p>}{auth?.configured===false&&<p className="muted">Login Google ainda não configurado neste ambiente.</p>}{auth===null&&<p className="muted">Não foi possível confirmar a disponibilidade do login.</p>}</>}
 {message&&<p role="status" className="muted">{message}</p>}{error&&<p className="error" role="alert">{error}</p>}</div><aside className="account-benefits"><div className="kicker">UM ESPAÇO QUE É SEU</div><h2>Sua carreira, em um só lugar.</h2><p><BriefcaseBusiness size={20}/> Organize candidaturas em um único painel.</p><p><BookOpen size={20}/> Guarde seus planos e análises com controle sobre os dados.</p><p><ShieldCheck size={20}/> Acesse em outros dispositivos, sem compartilhar sua senha.</p></aside></div><div className="note"><ShieldCheck size={20}/> A sincronização de currículos exige uma ação explícita no modo completo; descrições completas de vagas não são sincronizadas. Os dados de visitante permanecem separados no navegador.</div></section>
}
