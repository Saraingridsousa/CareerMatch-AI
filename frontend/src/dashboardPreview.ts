import type {RecordItem} from './libraryClient';
import type {TrackerData,Stage} from './trackerStore';
const date=1785500000;
const opportunities:{title:string;stage:Stage}[]=[
 {title:'Analista de Dados Jr.',stage:'interview'},
 {title:'Estágio em Automação',stage:'applied'},
 {title:'Desenvolvedor Python Jr.',stage:'saved'},
 {title:'Analista de BI Jr.',stage:'saved'},
 {title:'Assistente de Dados',stage:'closed'},
 {title:'Trainee de Tecnologia',stage:'offer'}
];
const tracker:TrackerData={vacancies:opportunities.map((v,i)=>({...v,id:'preview-v'+i,company:'Empresa fictícia '+(i+1),favorite:i===0,createdAt:new Date(date*1000).toISOString(),updatedAt:new Date(date*1000).toISOString()})),history:[]};
const records:RecordItem[]=[
 {id:'preview-a1',title:'Dados Jr.',createdAt:date,payload:{kind:'analysis',score:67,skills:[{skill:'Python',weight:2,status:'mentioned'},{skill:'SQL',weight:2,status:'missing'},{skill:'Pandas',weight:2,status:'mentioned'}]}},
 {id:'preview-a2',title:'Automação de processos',createdAt:date-86400,payload:{kind:'analysis',score:80,skills:[{skill:'Python',weight:2,status:'mentioned'},{skill:'Git',weight:2,status:'mentioned'},{skill:'Docker',weight:1,status:'missing'}]}},
 {id:'preview-a3',title:'Business Intelligence',createdAt:date-172800,payload:{kind:'analysis',score:40,skills:[{skill:'Excel',weight:2,status:'mentioned'},{skill:'SQL',weight:2,status:'missing'},{skill:'Power BI',weight:1,status:'learning'}]}},
 {id:'preview-plan',title:'Trilha de SQL',createdAt:date,payload:{kind:'plan',weeks:[1,2,3,4].map(week=>({week,focus:'SQL',hours:5,tasks:['Estudar conceitos','Praticar consultas'],deliverable:'Exercícios documentados'})),completed:['1-0','1-1','2-0']}},
 {id:'preview-interview',title:'Prática de entrevista',createdAt:date,payload:{kind:'interview',questions:6,answered:4,reviewed:3}}
];
export const previewData={tracker,records};
