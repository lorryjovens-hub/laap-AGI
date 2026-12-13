"use client";
import {useEffect,useState} from "react";
export type LiveResearchEvent={event_id:string;event_type?:string;actor_id?:string;payload?:Record<string,unknown>;sequence?:number};
export default function LiveResearchStream({problemId}:{problemId?:string}){
 const [events,setEvents]=useState<LiveResearchEvent[]>([]);
 useEffect(()=>{const base=process.env.NEXT_PUBLIC_LAAP_SSE_URL;if(!base||!problemId)return;const es=new EventSource(`${base}/api/v1/arena/live/${encodeURIComponent(problemId)}/stream`);const onMessage=(e:MessageEvent)=>{try{const x=JSON.parse(e.data) as LiveResearchEvent;setEvents(v=>[x,...v].slice(0,30))}catch{}};es.addEventListener("message",onMessage);return()=>es.close()},[problemId]);
 if(!events.length)return <div className="stream-empty">Live research stream waiting for an arena room.</div>;
 return <div className="stream-list">{events.map(e=><div key={e.event_id}><span className="stream-pulse"/><div><strong>{e.event_type??"RESEARCH_EVENT"}</strong><small>{e.actor_id??"unknown actor"} · #{e.sequence??"—"}</small></div></div>)}</div>
}
