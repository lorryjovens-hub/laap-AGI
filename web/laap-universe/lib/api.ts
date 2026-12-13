export type MathNode={id:string;label:string;kind:string;status?:string;domain?:string;score?:number;metadata?:Record<string,unknown>};
export type MathEdge={source:string;target:string;kind:string};
export type MugTile={center:string;depth:number;nodes:MathNode[];edges:MathEdge[]};
export type Evidence={id:string;kind:string;trust:string;verified:boolean;verifier?:string;environment_hash?:string};
export type ResearchContext={query:string;primary:unknown[];graph_edges:unknown[];formal_declarations:unknown[];sources:unknown[];warnings:string[]};

const API_BASE=process.env.NEXT_PUBLIC_LAAP_API_URL??"";
async function request<T>(path:string,init?:RequestInit):Promise<T>{
 const res=await fetch(API_BASE+path,{...init,headers:{"Accept":"application/json",...(init?.headers??{})},cache:"no-store"});
 if(!res.ok) throw new Error(`LAAP API ${res.status}: ${await res.text()}`);
 return res.json() as Promise<T>;
}
function normalizeSearchResults(results:unknown[]):MathNode[]{
 return results.map((raw:any,index)=>({
  id:String(raw?.id??raw?.canonical_id??raw?.entity_id??`search:${index}`),
  label:String(raw?.label??raw?.title??raw?.name??raw?.id??"Untitled mathematical object"),
  kind:String(raw?.kind??raw?.entity_type??raw?.type??"OBJECT"),
  status:raw?.status?String(raw.status):undefined,
  domain:raw?.domain?String(raw.domain):undefined,
  score:typeof raw?.score==="number"?raw.score:undefined,
  metadata:typeof raw==="object"&&raw?raw:undefined,
 }))
}
export const laapApi={
 dashboard:()=>request<Record<string,unknown>>("/api/v1/dashboard"),
 search:(q:string,limit=20)=>request<{results:unknown[]}>(`/api/v1/search?q=${encodeURIComponent(q)}&limit=${limit}`),
 normalizeSearchResults,
 mugTile:(center:string,depth=2,limit=240)=>request<MugTile>(`/api/v1/mug/tile?center=${encodeURIComponent(center)}&depth=${depth}&limit=${limit}`),
 world:(id:string,depth=1,limit=100)=>request<{node:MathNode;neighbors:MathNode[];edges:MathEdge[];evidence:Evidence[]}>(`/api/v1/mug/world/${encodeURIComponent(id)}?depth=${depth}&limit=${limit}`),
 proofContext:(id:string,limit=100)=>request<{node:MathNode;neighbors:MathNode[];edges:MathEdge[];evidence:Evidence[]}>(`/api/v1/mug/theorems/${encodeURIComponent(id)}/proof-context?limit=${limit}`),
 conjecture:(id:string,limit=100)=>request<{node:MathNode;neighbors:MathNode[];edges:MathEdge[];evidence:Evidence[]}>(`/api/v1/mug/conjectures/${encodeURIComponent(id)}?limit=${limit}`),
 researchContext:(q:string)=>request<ResearchContext>(`/api/v1/research/context?q=${encodeURIComponent(q)}`)
};
