import React from 'react';
import {CheckCircle2,CircleAlert,Info} from 'lucide-react';
export default function Notice({kind='info',children}:{kind?:'success'|'error'|'info';children:React.ReactNode}){
 const Icon=kind==='success'?CheckCircle2:kind==='error'?CircleAlert:Info;
 return <div className={'feedback-notice '+kind} role={kind==='error'?'alert':'status'}><Icon size={18}/><span>{children}</span></div>
}
