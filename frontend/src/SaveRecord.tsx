import Notice from './Notice';
import React,{useState} from 'react';
import {Save} from 'lucide-react';
import {libraryRequest,Payload,RecordItem} from './libraryClient';
export default function SaveRecord({accountId,payload,label,onSaved}:{accountId:string;payload:Payload;label:string;onSaved?:()=>void}){
 const [title,setTitle]=useState(''),[busy,setBusy]=useState(false),[message,setMessage]=useState(''),[error,setError]=useState('');
 async function save(){if(!title.trim())return;setBusy(true);setError('');setMessage('');try{await libraryRequest<RecordItem>(accountId,'','POST',{title:title.trim(),payload});setTitle('');setMessage('Registro salvo na biblioteca.');onSaved?.()}catch(e){setError(e instanceof Error?e.message:'Não foi possível salvar.')}finally{setBusy(false)}}
 return <div className="record-save"><label>{label}<input className="field" value={title} maxLength={100} onChange={e=>setTitle(e.target.value)} disabled={busy} placeholder="Nome para identificar o registro"/></label><button className="secondary" disabled={busy||!title.trim()} onClick={save}><Save size={16}/> {busy?'Salvando...':'Salvar na biblioteca'}</button>{message&&<Notice kind="success">{message}</Notice>}{error&&<Notice kind="error">{error}</Notice>}</div>
}
