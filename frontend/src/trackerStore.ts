// Browser-local persistence. No CV text, job description, or interview answers.
export const stages=['saved','applied','interview','offer','closed'] as const;
export type Stage=typeof stages[number];
export type Vacancy={id:string;title:string;company:string;stage:Stage;favorite:boolean;createdAt:string;updatedAt:string};
export type Snapshot={id:string;title:string;score:number|null;required:number;optional:number;matched:number;createdAt:string};
export type TrackerData={vacancies:Vacancy[];history:Snapshot[]};
export const emptyTracker=():TrackerData=>({vacancies:[],history:[]});
const DB='careermatch-local-v1';
const STORE='workspace';
function open():Promise<IDBDatabase>{
 return new Promise((resolve,reject)=>{
  const request=indexedDB.open(DB,1);
  request.onupgradeneeded=()=>{request.result.createObjectStore(STORE)};
  request.onsuccess=()=>resolve(request.result);
  request.onerror=()=>reject(request.error);
  request.onblocked=()=>reject(new Error('Banco local bloqueado por outra aba.'));
 });
}
export async function readTracker():Promise<TrackerData>{
 const db=await open();
 try{return await new Promise<TrackerData>((resolve,reject)=>{
  const tx=db.transaction(STORE,'readonly');const req=tx.objectStore(STORE).get('data');
  req.onsuccess=()=>resolve(req.result??emptyTracker());req.onerror=()=>reject(req.error);
  tx.onabort=()=>reject(tx.error);
 })}finally{db.close()}
}
// Read-modify-write inside one transaction prevents overwriting changes from another tab.
export async function changeTracker(change:(data:TrackerData)=>TrackerData):Promise<TrackerData>{
 const db=await open();
 try{return await new Promise<TrackerData>((resolve,reject)=>{
  const tx=db.transaction(STORE,'readwrite'),store=tx.objectStore(STORE),req=store.get('data');
  let next:TrackerData;
  req.onsuccess=()=>{try{next=change(req.result??emptyTracker());store.put(next,'data')}catch(e){tx.abort();reject(e)}};
  tx.oncomplete=()=>resolve(next);tx.onerror=()=>reject(tx.error);tx.onabort=()=>reject(tx.error??new Error('Operação cancelada.'));
 })}finally{db.close()}
}
export const newId=()=>globalThis.crypto?.randomUUID?.()??Array.from(globalThis.crypto.getRandomValues(new Uint8Array(16)),x=>x.toString(16).padStart(2,'0')).join('');

export function mergeTracker(old:TrackerData,incoming:TrackerData):TrackerData{
 const merge=<T extends {id:string}>(a:T[],b:T[])=>{const ids=new Set(a.map(x=>x.id));return [...a,...b.filter(x=>!ids.has(x.id))]};
 const vacancies=merge(old.vacancies,incoming.vacancies),history=merge(old.history,incoming.history);
 if(vacancies.length>200||history.length>200)throw Error('Limite de 200 registros por categoria.');
 return {vacancies,history}
}
// Reconstruct known fields only. Never accept arbitrary additional data or HTML.
export function parseTracker(raw:string):TrackerData{
 const input:unknown=JSON.parse(raw);
 const fail=()=>{throw Error('Arquivo de backup inválido ou incompatível.')};
 const obj=(x:unknown):Record<string,unknown>=>{if(!x||typeof x!=='object'||Array.isArray(x))throw Error('Registro inválido.');return x as Record<string,unknown>};
 const str=(x:unknown,max:number,min=0):string=>{if(typeof x!=='string'||x.length>max||x.trim().length<min)throw Error('Campo de texto inválido.');return x};
 const int=(x:unknown,max:number):number=>{if(typeof x!=='number'||!Number.isInteger(x)||x<0||x>max)throw Error('Número inválido.');return x};
 const date=(x:unknown)=>{const s=str(x,40,1);if(!Number.isFinite(Date.parse(s)))throw Error('Data inválida.');return s};
 const root=obj(input);
 if(!Array.isArray(root.vacancies)||!Array.isArray(root.history)||root.vacancies.length>200||root.history.length>200)return fail() as never;
 const vacancies:Vacancy[]=root.vacancies.map(item=>{const r=obj(item);const stage=str(r.stage,20) as Stage;if(!stages.includes(stage)||typeof r.favorite!=='boolean')return fail() as never;return {id:str(r.id,100,1),title:str(r.title,100,1),company:str(r.company,100),stage,favorite:r.favorite,createdAt:date(r.createdAt),updatedAt:date(r.updatedAt)}});
 const history:Snapshot[]=root.history.map(item=>{const r=obj(item);return {id:str(r.id,100,1),title:str(r.title,100,1),score:r.score===null?null:int(r.score,100),required:int(r.required,200),optional:int(r.optional,200),matched:int(r.matched,200),createdAt:date(r.createdAt)}});
 for(const items of [vacancies,history])if(new Set(items.map(x=>x.id)).size!==items.length)throw Error('O backup possui registros duplicados.');
 return {vacancies,history}
}
