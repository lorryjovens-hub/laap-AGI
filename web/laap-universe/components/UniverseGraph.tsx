"use client";
import {Canvas,useFrame,useThree} from "@react-three/fiber";
import {Line,OrbitControls,Text} from "@react-three/drei";
import * as THREE from "three";
import {useMemo,useRef} from "react";
import type {MathNode,MathEdge} from "../lib/api";

function Node({node,position,onSelect}:{node:MathNode;position:THREE.Vector3;onSelect:(n:MathNode)=>void}){
  const ref=useRef<THREE.Mesh>(null);
  const scale=node.status==="VERIFIED"?1.25:node.status==="DISPROVED"?.72:1;
  useFrame(({clock})=>{if(ref.current)ref.current.scale.setScalar(scale*(1+Math.sin(clock.elapsedTime*1.5+position.x)*.035))});
  return <group position={position} onClick={(e)=>{e.stopPropagation();onSelect(node)}}>
    <mesh ref={ref}><sphereGeometry args={[.055,12,12]}/><meshStandardMaterial emissiveIntensity={node.status==="VERIFIED"?3:1.2} emissive={node.status==="VERIFIED"?"#b9f6ff":"#5aa9c2"} color={node.status==="DISPROVED"?"#6b5360":"#a9e9f5"}/></mesh>
  </group>
}
function Scene({nodes,edges,onSelect}:{nodes:MathNode[];edges:MathEdge[];onSelect:(n:MathNode)=>void}){
  const positions=useMemo(()=>new Map(nodes.map((n,i)=>[n.id,new THREE.Vector3(Math.cos(i*2.399)*(.7+Math.sqrt(i/nodes.length)*2.3),Math.sin(i*1.71)*1.6,Math.sin(i*2.399)*(.7+Math.sqrt(i/nodes.length)*2.3))])),[nodes]);
  const {camera}=useThree(); void camera;
  return <><ambientLight intensity={.5}/><pointLight position={[2,2,4]} intensity={8}/>{edges.slice(0,500).map((e,i)=>{const a=positions.get(e.source),b=positions.get(e.target);return a&&b?<Line key={i} points={[a,b]} color="#8bdbea" transparent opacity={.11} lineWidth={.5}/>:null})}{nodes.map(n=><Node key={n.id} node={n} position={positions.get(n.id)!} onSelect={onSelect}/>)}</>
}
export default function UniverseGraph({nodes,edges,onSelect}:{nodes:MathNode[];edges:MathEdge[];onSelect:(n:MathNode)=>void}){
 return <Canvas camera={{position:[0,0,6],fov:50}} dpr={[1,1.6]}><Scene nodes={nodes} edges={edges} onSelect={onSelect}/><OrbitControls enablePan minDistance={2.5} maxDistance={12} enableDamping dampingFactor={.06}/><Text position={[0,-2.5,0]} fontSize={.12} color="#6d8995">MUG · MATHEMATICAL UNIVERSE GRAPH</Text></Canvas>
}
