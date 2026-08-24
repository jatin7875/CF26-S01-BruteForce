import type { ReactNode } from "react";
import type { Severity } from "../types";
export function PageHeader({eyebrow,title,subtitle,actions}:{eyebrow:string,title:string,subtitle?:string,actions?:ReactNode}){return <div className="page-title"><div><p>{eyebrow}</p><h1>{title}</h1>{subtitle&&<span>{subtitle}</span>}</div>{actions}</div>}
export function SeverityBadge({value}:{value:Severity}){return <span className={`severity-badge severity-${value.toLowerCase()}`}>{value}</span>}
export function StatusBadge({value}:{value:string}){return <span className={`status-badge status-${value.toLowerCase()}`}>{value}</span>}
export function MetricStrip({items}:{items:{label:string,value:string|number,note:string}[]}){return <section className="metric-strip">{items.map(x=><div key={x.label}><span>{x.label}</span><strong>{x.value}</strong><small>{x.note}</small></div>)}</section>}
export function LoadingRows(){return <div className="loading-rows">{Array.from({length:6},(_,i)=><i key={i}/>)}</div>}
export function EmptyState({children}:{children:ReactNode}){return <div className="empty-state">{children}</div>}
