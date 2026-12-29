"use client";
import { useState } from "react";

type LocalProfessor = {
  id:number; full_name:string; title?:string|null; department?:string|null;
  country:string; profile_url?:string|null; research_areas:string;
  recruitment_status:string; funding_type:string; last_verified_at?:string|null;
};
type DiscoveredAuthor = {
  openalex_id:string|null; full_name:string; orcid:string|null;
  works_count:number; cited_by_count:number; country_code:string|null;
  institutions:{openalex_id:string|null;name:string|null;country_code:string|null;ror:string|null;type:string|null}[];
  research_topics:{openalex_id:string|null;name:string|null;score:number|null}[];
  profile_url:string|null; recruitment_status:string; recruitment_note:string;
};
const API=process.env.NEXT_PUBLIC_API_URL??"http://localhost:8000";
const labels:Record<string,string>={actively_recruiting:"Actively recruiting",welcomes_enquiries:"Welcomes enquiries",advertised_position:"Advertised position",not_currently_recruiting:"Not recruiting",unknown:"Status unknown"};

export default function Home(){
 const [mode,setMode]=useState<"openalex"|"database">("openalex");
 const [items,setItems]=useState<LocalProfessor[]>([]);
 const [authors,setAuthors]=useState<DiscoveredAuthor[]>([]);
 const [q,setQ]=useState(""); const [country,setCountry]=useState("");
 const [status,setStatus]=useState(""); const [loading,setLoading]=useState(false);
 const [error,setError]=useState(""); const [notice,setNotice]=useState("");

 async function search(){
  if(q.trim().length<2){setError("Enter at least two characters to search.");return;}
  setLoading(true);setError("");setNotice("");setItems([]);setAuthors([]);
  const params=new URLSearchParams();
  try{
   if(mode==="openalex"){
    params.set("search",q.trim());params.set("per_page","20");
    if(country.trim()){
     if(!/^[A-Za-z]{2}$/.test(country.trim()))throw new Error("For OpenAlex country filtering, enter a two-letter country code such as GB, US, IN or AU.");
     params.set("country_code",country.trim().toUpperCase());
    }
    const response=await fetch(`${API}/api/v1/discovery/openalex/authors?${params}`,{cache:"no-store"});
    if(!response.ok){const body=await response.json().catch(()=>({}));throw new Error(body.detail??"OpenAlex discovery request failed.");}
    const data=await response.json();setAuthors(data.results??[]);setNotice(data.notice??"");
   }else{
    params.set("q",q.trim());if(country.trim())params.set("country",country.trim());if(status)params.set("status",status);
    const response=await fetch(`${API}/api/v1/professors?${params}`,{cache:"no-store"});
    if(!response.ok)throw new Error("The PhDCompass database search failed.");
    setItems(await response.json());
   }
  }catch(e){setError(e instanceof Error?e.message:"Something went wrong. Please try again.");}
  finally{setLoading(false);}
 }

 return <main className="shell">
  <nav className="nav"><a className="brand" href="#">PhD<span>Compass</span></a><span className="navtag">GLOBAL RESEARCH DISCOVERY</span></nav>
  <section className="hero"><div className="eyebrow">A better starting point for your PhD search</div><h1>Find the people<br/>behind the research.</h1><p>Explore researchers around the world, understand what they work on, and follow the evidence to potential PhD opportunities.</p></section>
  <div className="modebar" role="group" aria-label="Search source">
   <button className={mode==="openalex"?"mode active":"mode"} onClick={()=>{setMode("openalex");setError("");setAuthors([]);setItems([]);}}>Discover globally <span>OpenAlex</span></button>
   <button className={mode==="database"?"mode active":"mode"} onClick={()=>{setMode("database");setError("");setAuthors([]);setItems([]);}}>PhDCompass records <span>Curated</span></button>
  </div>
  <section className="search" aria-label="Search researchers">
   <input aria-label="Researcher or research topic" placeholder="Try: natural language processing, robotics, a researcher's name…" value={q} onChange={e=>setQ(e.target.value)} onKeyDown={e=>e.key==="Enter"&&search()}/>
   <input aria-label="Country filter" placeholder={mode==="openalex"?"Country code (GB, US, IN…)":"Country name"} value={country} onChange={e=>setCountry(e.target.value)} onKeyDown={e=>e.key==="Enter"&&search()}/>
   {mode==="database"&&<select aria-label="Recruitment status" value={status} onChange={e=>setStatus(e.target.value)}><option value="">All statuses</option><option value="actively_recruiting">Actively recruiting</option><option value="welcomes_enquiries">Welcomes enquiries</option><option value="advertised_position">Advertised position</option><option value="unknown">Unknown</option></select>}
   <button onClick={search} disabled={loading}>{loading?"Searching…":"Search"}</button>
  </section>
  <div className="meta"><span><b>Global coverage</b> · researchers worldwide</span><span><b>Research fit</b> · topics and affiliations</span><span><b>Evidence first</b> · no invented recruitment claims</span></div>
  <section>
   <div className="sectionhead"><h2>{mode==="openalex"?"Researcher discovery":"PhDCompass database"}</h2><span>{loading?"Searching…":mode==="openalex"?`${authors.length} researchers`:`${items.length} records`}</span></div>
   {error&&<div className="notice error">{error}</div>}
   {!loading&&!error&&mode==="openalex"&&authors.length===0&&<div className="empty">Search a research area, institution, or scholar name to discover academic authors from OpenAlex.</div>}
   {!loading&&!error&&mode==="database"&&items.length===0&&<div className="empty">No matching curated records yet. Researcher discovery and verified recruitment records are kept separate.</div>}
   <div className="grid">
    {mode==="openalex"&&authors.map((a,i)=><article className="card" key={a.openalex_id??i}>
     <div className="cardtop"><span className="pill gray">Researcher · OpenAlex</span><span className="pill gray">Recruitment unknown</span></div>
     <h3>{a.full_name}</h3>
     <div className="inst">{a.institutions.map(x=>x.name).filter(Boolean).join(" · ")||"Institution not listed"}{a.country_code? ` · ${a.country_code}`:""}</div>
     <div className="tags">{a.research_topics.slice(0,4).map(t=><span className="tag" key={t.openalex_id??t.name}>{t.name}</span>)}</div>
     <div className="stats"><span><b>{a.works_count.toLocaleString()}</b> works</span><span><b>{a.cited_by_count.toLocaleString()}</b> citations</span></div>
     <div className="foot">{a.recruitment_note}</div>
     <div className="links">{a.profile_url&&<a href={a.profile_url} target="_blank" rel="noreferrer">OpenAlex profile ↗</a>}{a.orcid&&<a href={a.orcid} target="_blank" rel="noreferrer">ORCID ↗</a>}</div>
    </article>)}
    {mode==="database"&&items.map(x=><article className="card" key={x.id}>
     <div className="cardtop"><span className={`pill ${x.recruitment_status==="unknown"?"gray":""}`}>{labels[x.recruitment_status]??x.recruitment_status}</span></div>
     <h3>{x.title?x.title+" ":""}{x.full_name}</h3><div className="inst">{x.department??"Researcher"} · {x.country}</div>
     <div className="tags">{x.research_areas.split(",").filter(Boolean).slice(0,4).map(t=><span className="tag" key={t}>{t.trim()}</span>)}</div>
     <div className="foot">Funding: {x.funding_type.replaceAll("_"," ")} · {x.last_verified_at? `Verified ${new Date(x.last_verified_at).toLocaleDateString()}`:"Not yet verified"}</div>
     {x.profile_url&&<div className="links"><a href={x.profile_url} target="_blank" rel="noreferrer">Official profile ↗</a></div>}
    </article>)}
   </div>
  </section>
  {mode==="openalex"&&<div className="notice"><b>Important:</b> OpenAlex helps us find researchers and understand their scholarly work. It does not tell us whether they are professors, accepting PhD students, or offering funding. PhDCompass will verify those claims separately against official university and lab sources.</div>}
  {mode==="database"&&notice&&<div className="notice">{notice}</div>}
 </main>;
}
