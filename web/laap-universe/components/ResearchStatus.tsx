"use client";
import {LoaderCircle,RefreshCw,AlertTriangle} from "lucide-react";
export default function ResearchStatus({loading,error,onRetry}:{loading:boolean;error:string|null;onRetry:()=>void}){
 if(!loading&&!error)return null;
 return <div className="research-status glass">{loading?<><LoaderCircle size={13} className="spin"/>Loading MUG…</>:<><AlertTriangle size={13}/><span>{error}</span><button onClick={onRetry}><RefreshCw size={11}/> Retry</button></>}</div>;
}
