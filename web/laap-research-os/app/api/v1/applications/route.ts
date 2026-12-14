import { NextResponse } from "next/server";
const insights=[
{id:"insight:formal-proof-search",title:"Formal proof search as a verified optimization loop",domains:["AI","formal-methods","software-verification"],verified:true},
{id:"insight:complexity-structure",title:"Mathematical structure as an algorithm-design signal",domains:["algorithms","AI","optimization"],verified:true},
];
const applications=[
{id:"app:proof-router",insightId:"insight:formal-proof-search",target:"AI proof router",change:"Rank proof-search branches using verified structural heuristics",metric:"verified proof rate",stage:"algorithm",expectedGain:.20},
{id:"app:complexity-scheduler",insightId:"insight:complexity-structure",target:"research scheduler",change:"Route experiments using complexity-aware budgets",metric:"verified result / compute",stage:"benchmark",expectedGain:.12},
];
export async function GET(){return NextResponse.json({insights,applications:applications.map(a=>({application_id:a.id,insight_id:a.insightId,target_system:a.target,algorithmic_change:a.change,measurable_metric:a.metric,stage:a.stage,expected_gain:a.expectedGain})),stages:["discovery","mechanism","algorithm","benchmark","prototype","deployment"]});}
