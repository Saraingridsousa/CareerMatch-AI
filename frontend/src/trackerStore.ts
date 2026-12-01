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
