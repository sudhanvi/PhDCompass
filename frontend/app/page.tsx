"use client";
import { useState } from "react";

type LocalProfessor = {
  id:number; full_name:string; title?:string|null; department?:string|null;
  country:string; profile_url?:string|null; research_areas:string;
  recruitment_status:string; funding_type:string; last_verified_at?:string|null;
  works_count?:number; cited_by_count?:number; orcid?:string|null; source?:string;
};
type ResearcherProfile = { researcher: DiscoveredAuthor; recent_works: {openalex_id:string|null;title:string;publication_year:number|null;publication_date:string|null;doi:string|null;work_type:string|null;cited_by_count:number;venue:string|null;landing_page_url:string|null;authors:string[]}[]; works_count_returned:number; source:string; notice:string; };
type DiscoveredAuthor = {
  openalex_id:string|null; full_name:string; orcid:string|null;
  works_count:number; cited_by_count:number; country_code:string|null;
  institutions:{openalex_id:string|null;name:string|null;country_code:string|null;ror:string|null;type:string|null}[];
  research_topics:{openalex_id:string|null;name:string|null;score:number|null}[];
  profile_url:string|null; recruitment_status:string; recruitment_note:string;
};
const API=process.env.NEXT_PUBLIC_API_URL??"";
const labels:Record<string,string>={actively_recruiting:"Actively recruiting",welcomes_enquiries:"Welcomes enquiries",advertised_position:"Advertised position",not_currently_recruiting:"Not recruiting",unknown:"Status unknown"};

export default function Home(){
 const [mode,setMode]=useState<"openalex"|"database">("openalex");
 const [items,setItems]=useState<LocalProfessor[]>([]);
 const [authors,setAuthors]=useState<DiscoveredAuthor[]>([]);
 const [q,setQ]=useState(""); const [country,setCountry]=useState("");
 const [status,setStatus]=useState(""); const [loading,setLoading]=useState(false);
 const [error,setError]=useState(""); const [notice,setNotice]=useState("");
 const [profile,setProfile]=useState<ResearcherProfile|null>(null); const [profileLoading,setProfileLoading]=useState(false); const [profileError,setProfileError]=useState(""); const [selectedProfileId,setSelectedProfileId]=useState<string|null>(null);

 async function loadProfile(openalexId:string|null){
  if(!openalexId)return;
  const authorId=openalexId.split("/").filter(Boolean).pop();
  if(!authorId)return;
  setSelectedProfileId(openalexId);setProfileLoading(true);setProfileError("");setProfile(null);
  try{
   const response=await fetch(`/api/authors/${encodeURIComponent(authorId)}?works_limit=10`,{cache:"no-store"});
   if(!response.ok){const body=await response.json().catch(()=>({}));throw new Error(body.detail??"Could not load this researcher profile.");}
   setProfile(await response.json());
  }catch(e){setProfileError(e instanceof Error?e.message:"Could not load researcher profile.");}
  finally{setProfileLoading(false);}
 }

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
    const response=await fetch(`/api/authors?${params}`,{cache:"no-store"});
    if(!response.ok){const body=await response.json().catch(()=>({}));throw new Error(body.detail??"OpenAlex discovery request failed.");}
    const data=await response.json();setAuthors(data.results??[]);setNotice(data.notice??"");
   }else{
    if(!API)throw new Error("Set NEXT_PUBLIC_API_URL to your deployed PhDCompass FastAPI service to search saved researchers.");
    params.set("q",q.trim());if(country.trim())params.set("country",country.trim().toUpperCase());
    const response=await fetch(`${API}/api/v1/researchers?${params}`,{cache:"no-store"});
    if(!response.ok)throw new Error("The saved researcher database search failed.");
    setItems(await response.json());
   }
  }catch(e){setError(e instanceof Error?e.message:"Something went wrong. Please try again.");}
  finally{setLoading(false);}
 }

 return <main className="shell">
  <nav className="nav"><a className="brand" href="#">PhD<span>Compass</span></a><span className="navtag">GLOBAL RESEARCH DISCOVERY</span></nav>
  <section className="hero"><div className="eyebrow">A better starting point for your PhD search</div><h1>Find the people<br/>behind the research.</h1><p>Explore researchers around the world, understand what they work on, and follow the evidence to potential PhD opportunities.</p></section>
  <div className="modebar" role="group" aria-label="Search source">
   <button className={mode==="openalex"?"mode active":"mode"} onClick={()=>{setMode("openalex");setError("");setAuthors([]);setItems([]);}}>Discover globally <span>OpenAlex · Live</span></button>
   <button className={mode==="database"?"mode active":"mode"} onClick={()=>{setMode("database");setError("");setAuthors([]);setItems([]);}}>Saved researchers <span>Database</span></button>
  </div>
  <section className="search" aria-label="Search researchers">
   <input aria-label="Researcher or research topic" placeholder="Try: natural language processing, robotics, a researcher's name…" value={q} onChange={e=>setQ(e.target.value)} onKeyDown={e=>e.key==="Enter"&&search()}/>
   <input aria-label="Country filter" placeholder={mode==="openalex"?"Country code (GB, US, IN…)":"Country code (GB, US, IN…)"} value={country} onChange={e=>setCountry(e.target.value)} onKeyDown={e=>e.key==="Enter"&&search()}/>
   <button onClick={search} disabled={loading}>{loading?"Searching…":"Search"}</button>
  </section>
  <div className="meta"><span><b>Global coverage</b> · researchers worldwide</span><span><b>Research fit</b> · topics and affiliations</span><span><b>Evidence first</b> · no invented recruitment claims</span></div>
  <section>
   <div className="sectionhead"><h2>{mode==="openalex"?"Researcher discovery":"Saved researchers"}</h2><span>{loading?"Searching…":mode==="openalex"?`${authors.length} researchers`:`${items.length} records`}</span></div>
   {error&&<div className="notice error">{error}</div>}
   {!loading&&!error&&mode==="openalex"&&authors.length===0&&<div className="empty">Search a research area, institution, or scholar name to discover academic authors from OpenAlex. Results are also saved to your PhDCompass database when the backend is connected.</div>}
   {!loading&&!error&&mode==="database"&&items.length===0&&<div className="empty">No saved researchers yet. Run a search in Discover globally first; matching OpenAlex profiles will be stored here automatically.</div>}
   <div className="grid">
    {mode==="openalex"&&authors.map((a,i)=><article className="card" key={a.openalex_id??i}>
     <div className="cardtop"><span className="pill gray">Researcher · OpenAlex</span><span className="pill gray">Recruitment unknown</span></div>
     <h3>{a.full_name}</h3>
     <div className="inst">{a.institutions.map(x=>x.name).filter(Boolean).join(" · ")||"Institution not listed"}{a.country_code? ` · ${a.country_code}`:""}</div>
     <div className="tags">{a.research_topics.slice(0,4).map(t=><span className="tag" key={t.openalex_id??t.name}>{t.name}</span>)}</div>
     <div className="stats"><span><b>{a.works_count.toLocaleString()}</b> works</span><span><b>{a.cited_by_count.toLocaleString()}</b> citations</span></div>
     <div className="foot">{a.recruitment_note}</div>
     <div className="links"><button className="textbutton" onClick={()=>loadProfile(a.openalex_id)} disabled={profileLoading}>View research profile ↓</button>{a.profile_url&&<a href={a.profile_url} target="_blank" rel="noreferrer">OpenAlex ↗</a>}{a.orcid&&<a href={a.orcid} target="_blank" rel="noreferrer">ORCID ↗</a>}</div>
     {profileLoading&&selectedProfileId===a.openalex_id&&<div className="profilepanel">Loading recent publications…</div>}
     {profileError&&selectedProfileId===a.openalex_id&&<div className="profilepanel">{profileError}</div>}
     {profile?.researcher.openalex_id===a.openalex_id&&<div className="profilepanel">
      <h4>Recent research</h4><p>{profile.notice}</p>
      {profile.recent_works.length===0&&<p>No recent indexed works were returned.</p>}
      {profile.recent_works.map((work,j)=><div className="work" key={work.openalex_id??j}>
       <strong>{work.title}</strong><span>{[work.publication_year,work.venue,work.work_type?.replaceAll("_"," ")].filter(Boolean).join(" · ")}</span>
       {work.authors.length>0&&<span>{work.authors.join(", ")}</span>}
       <div className="links">{work.doi&&<a href={work.doi} target="_blank" rel="noreferrer">DOI ↗</a>}{work.landing_page_url&&<a href={work.landing_page_url} target="_blank" rel="noreferrer">Read paper ↗</a>}</div>
      </div>)}
     </div>}
    </article>)}
    {mode==="database"&&items.map(x=><article className="card" key={x.id}>
     <div className="cardtop"><span className="pill gray">Researcher · {x.source??"OpenAlex"}</span><span className="pill gray">{labels[x.recruitment_status]??"Status unknown"}</span></div>
     <h3>{x.full_name}</h3><div className="inst">{x.department??"Institution not listed"} · {x.country}</div>
     <div className="tags">{x.research_areas.split(",").filter(Boolean).slice(0,5).map(t=><span className="tag" key={t}>{t.trim()}</span>)}</div>
     <div className="stats"><span><b>{(x.works_count??0).toLocaleString()}</b> works</span><span><b>{(x.cited_by_count??0).toLocaleString()}</b> citations</span></div>
     <div className="foot">Researcher discovery record. Recruitment and funding have not been independently verified.</div>
     <div className="links">{x.profile_url&&<a href={x.profile_url} target="_blank" rel="noreferrer">OpenAlex profile ↗</a>}{x.orcid&&<a href={x.orcid} target="_blank" rel="noreferrer">ORCID ↗</a>}</div>
    </article>)}
   </div>
  </section>
  {mode==="openalex"&&<div className="notice"><b>Important:</b> OpenAlex helps us find researchers and understand their scholarly work. It does not tell us whether they are professors, accepting PhD students, or offering funding. PhDCompass stores discovery records separately and verifies recruitment claims against official university and lab sources.</div>}
  {mode==="database"&&<div className="notice">Saved records are sourced from OpenAlex. Researcher identity and publication metrics are discovery data, not confirmation of supervisory status or recruitment.</div>}
 </main>;
}
