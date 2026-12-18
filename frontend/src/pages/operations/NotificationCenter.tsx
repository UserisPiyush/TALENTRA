import {useEffect,useState} from "react";
import {member4Api,operationsApi} from "../../services/member4Api";
export default function NotificationCenter({accessToken}:{accessToken:string}){
 const [items,setItems]=useState<any[]>([]),[error,setError]=useState("");
 async function load(){try{setItems(await member4Api.notifications(accessToken))}catch(e:any){setError(e.message)}}
 useEffect(()=>{load()},[accessToken]);
 async function mark(id:number){try{await operationsApi.markNotificationRead(accessToken,id);await load()}catch(e:any){setError(e.message)}}
 return <main className="mx-auto max-w-4xl space-y-5 p-6"><h1 className="text-2xl font-bold">Notification centre</h1>{error&&<p role="alert" className="text-red-700">{error}</p>}{items.map(n=><article key={n.id} className="flex items-start justify-between gap-4 rounded-xl border bg-white p-4"><div><h2 className="font-semibold">{n.title}</h2><p className="text-sm text-slate-600">{n.body}</p><p className="mt-1 text-xs text-slate-400">{n.category} · {n.created_at}</p></div>{!n.read&&<button onClick={()=>mark(n.id)} className="shrink-0 rounded border px-3 py-1 text-sm">Mark read</button>}</article>)}{!items.length&&<p className="text-slate-500">You're all caught up.</p>}</main>
}
