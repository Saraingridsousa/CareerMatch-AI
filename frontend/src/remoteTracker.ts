import type {TrackerData} from './trackerStore';

type Stored={revision:number;data:TrackerData};
async function decode(response:Response):Promise<Stored>{
 if(!response.ok){const error=await response.json().catch(()=>null);throw new Error(typeof error?.detail==='string'?error.detail:'Não foi possível acessar os dados da conta.')}
 return response.json();
}
export async function readRemoteTracker():Promise<TrackerData>{
 return (await decode(await fetch('/api/auth/tracker',{cache:'no-store'}))).data;
}
export async function changeRemoteTracker(change:(old:TrackerData)=>TrackerData):Promise<TrackerData>{
 const latest=await decode(await fetch('/api/auth/tracker',{cache:'no-store'}));
 const data=change(latest.data);
 return (await decode(await fetch('/api/auth/tracker',{method:'PUT',headers:{'Content-Type':'application/json','X-CareerMatch-Action':'1'},body:JSON.stringify({revision:latest.revision,data})}))).data;
}
