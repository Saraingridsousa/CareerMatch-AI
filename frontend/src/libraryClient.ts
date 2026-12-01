export type Week={week:number;focus:string;hours:number;tasks:string[];deliverable:string};
export type Payload=
 |{kind:'resume';text:string;consent:true}
 |{kind:'analysis';skills:{skill:string;status:'mentioned'|'negative'|'learning'|'review'|'missing';weight:1|2}[];score?:number|null}
 |{kind:'plan';weeks:Week[];completed:string[]}
 |{kind:'interview';questions:number;answered:number;reviewed:number};
export type RecordItem={id:string;title:string;createdAt:number;payload:Payload};
export async function libraryRequest<T>(accountId:string,path='',method='GET',body?:object):Promise<T>{
 const res=await fetch('/api/auth/library'+path,{method,cache:'no-store',headers:{'X-CareerMatch-Account':accountId,'X-CareerMatch-Action':'1','Content-Type':'application/json'},body:body===undefined?undefined:JSON.stringify(body)});
 if(!res.ok){const data=await res.json().catch(()=>null);throw new Error(typeof data?.detail==='string'?data.detail:'Não foi possível acessar a biblioteca.')}
 return res.json();
}
export async function listLibrary(accountId:string,includeResumes=true){return (await libraryRequest<{records:RecordItem[]}>(accountId,includeResumes?'':'?include_resumes=false')).records}
