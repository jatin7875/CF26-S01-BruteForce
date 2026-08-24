"use client";
import { useEffect,useState } from "react";
import { Activity, Bell, GitBranch, History, LayoutDashboard, Radio, Server, Siren, UserRound } from "lucide-react";
import { NavLink, Outlet } from "react-router-dom";
const nav=[
 {group:"OPERATIONS",items:[[/overview/,"Overview",LayoutDashboard],[/events/,"Live Events",Radio],[/incidents/,"Incident Center",Siren],[/replay/,"Replay Studio",History]]},
 {group:"ANALYSIS",items:[[/provenance/,"Provenance",GitBranch],[/services/,"Service Health",Server],[/load-testing/,"Load Testing",Activity]]}
] as const;
export function AppShell(){
 const [now,setNow]=useState(new Date()); const [open,setOpen]=useState(false);
 useEffect(()=>{const id=setInterval(()=>setNow(new Date()),1000);return()=>clearInterval(id)},[]);
 return <main className="ops-shell">
  <aside className={`sidebar ${open?'open':''}`}>
   <div className="brand-mark">CP</div><div className="brand-copy"><strong>CityPulse</strong><span>EVENT FABRIC</span></div>
   <nav>{nav.map(g=><div key={g.group}><p>{g.group}</p>{g.items.map(([to,label,Icon])=><NavLink key={label} to={to.source} className={({isActive})=>isActive?'active':''} onClick={()=>setOpen(false)}><Icon size={15}/><span>{label}</span></NavLink>)}</div>)}</nav>
   <div className="sidebar-status"><i/>Event fabric active</div>
  </aside>
  <section className="workspace">
   <header className="topbar"><button className="mobile-nav" onClick={()=>setOpen(x=>!x)}>CP</button><div className="center-name"><strong>City Operations Center</strong><span>Nagpur Integrated Command</span></div><div className="system-readout"><b>SIMULATION</b><span>NAGPUR CITY</span><span className="healthy"><i/>SYSTEM HEALTHY</span><time>{now.toLocaleTimeString('en-IN',{hour12:false})}</time><Bell size={15}/><UserRound size={16}/></div></header>
   <div className="content"><Outlet/></div>
   <footer><span>Environment: <b>Simulation</b></span><span>Event fabric: <b>Active</b></span><span>Gateway latency: <b>18 ms</b></span><span>Last sync: <b>NOW</b></span></footer>
  </section>
 </main>
}
