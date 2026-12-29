"use client";
import { useEffect, useMemo, useState } from "react";
type Professor={id:number;full_name:string;title?:string|null;department?:string|null;country:string;profile_url?:string|null;research_areas:string;recruitment_status:string;funding_type:string;last_verified_at?:string|null};
const API=process.env.NEXT_PUBLIC_API_URL??"http://localhost:8000";
const labels:Record<string,string>={actively_recruiting:"Actively recruiting",welcomes_enquiries:"Welcomes enquiries",advertised_position:"Advertised position",not_currently_recruiting:"Not recruiting",unknown:"Status unknown"};
export default function Home(){
 const [items,setItems]=useState<Professor[]>([]),[q,setQ]=useState(""),[country,setCountry]=useState(""),[area,setArea]=useState(""),[status,setStatus]=useState(""),[loading,setLoading]=useState(true),[error,setError]=useState("");
 async function search(){
  setLoading(true);setError("");const p=new URLSearchParams();if(q)p.set("q",q);if(country)p.set("country",country);if(area)p.set("research_area",area);if(status)p.set("status",status);
  try{const r=await fetch(`${API}/api/v1/professors?${p}`,{cache:"no-store"});if(!r.ok)throw new Error();setItems(await r.json());}catch{setError("The API is not reachable yet. Start it with docker compose up --build.");setItems([]);}finally{setLoading(false);}
 }
 useEffect(()=>{void search();},[]);const count=useMemo(()=>`${items.length} result${items.length===1?"":"s"}`,[items]);
 return <main className="shell">
  <nav className="nav"><a className="brand" href="#">PhD<span>Compass</span></a><span className="navtag">GLOBAL RESEARCH DISCOVERY</span></nav>
  <section className="hero"><div className="eyebrow">Find your next research direction</div><h1>Find the people<br/>behind the research.</h1><p>Discover academic supervisors and research opportunities around the world. Explore research fit, recruitment signals, and the evidence behind every status.</p></section>
  <section className="search" aria-label="Search academics">
   <input aria-label="Name or keyword" placeholder="Name, university or keyword" value={q} onChange={e=>setQ(e.target.value)} onKeyDown={e=>e.key==="Enter"&&search()}/>
   <input aria-label="Research area" placeholder="Research area" value={area} onChange={e=>setArea(e.target.value)} onKeyDown={e=>e.key==="Enter"&&search()}/>
   <input aria-label="Country" placeholder="Country" value={country} onChange={e=>setCountry(e.target.value)} onKeyDown={e=>e.key==="Enter"&&search()}/>
   <button onClick={search}>Search</button>
  </section>
  <div className="meta"><span><b>Evidence first</b> · source-backed recruitment signals</span><span><b>Global</b> · all research disciplines</span><span><b>Transparent</b> · verification dates</span></div>
  <section><div className="sectionhead"><h2>Explore researchers</h2><span>{loading?"Searching…":count}</span></div>
   <div className="search" style={{marginBottom:16,gridTemplateColumns:"1fr auto"}}><select aria-label="Recruitment status" value={status} onChange={e=>setStatus(e.target.value)}><option value="">All recruitment statuses</option><option value="actively_recruiting">Actively recruiting</option><option value="welcomes_enquiries">Welcomes enquiries</option><option value="advertised_position">Advertised position</option><option value="unknown">Unknown</option></select><button onClick={search}>Apply filters</button></div>
   {error&&<div className="notice">{error}</div>}{!loading&&!error&&items.length===0&&<div className="notice">No matching researcher profiles yet. The database is starting small; contribute an officially sourced profile to help it grow.</div>}
   <div className="grid">{items.map(x=><article className="card" key={x.id}><span className={`pill ${x.recruitment_status==="unknown"?"gray":""}`}>{labels[x.recruitment_status]??x.recruitment_status}</span><h3>{x.title?x.title+" ":""}{x.full_name}</h3><div className="inst">{x.department??"Researcher"} · {x.country}</div><div className="tags">{x.research_areas.split(",").filter(Boolean).slice(0,4).map(t=><span className="tag" key={t}>{t.trim()}</span>)}</div><div className="foot">Funding: {x.funding_type.replaceAll("_"," ")} · {x.last_verified_at? `Verified ${new Date(x.last_verified_at).toLocaleDateString()}`:"Not yet verified"}</div>{x.profile_url&&<p><a href={x.profile_url} target="_blank" rel="noreferrer" style={{color:"var(--green)",fontSize:13,fontWeight:700}}>Official profile ↗</a></p>}</article>)}</div>
  </section><div className="notice"><b>Our standard:</b> Unknown does not mean not recruiting. PhDCompass only marks someone as actively recruiting when current, traceable evidence supports that claim.</div>
 </main>;
}
