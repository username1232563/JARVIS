import { useEffect, useState } from "react";

const API = "http://127.0.0.1:8000";

export default function AIProviderPanel({ provider, onProviderChange, model, onModelChange }) {
  const [providers,setProviders] = useState([]);
  const [key,setKey] = useState("");
  const [status,setStatus] = useState("");
  const [busy,setBusy] = useState(false);

  async function refresh() {
    try {
      const response=await fetch(API+"/api/ai/providers");
      const data=await response.json();
      if(!response.ok) throw new Error(data.detail || "Kunne ikke hente AI-leverandører.");
      setProviders(data.providers || []);
      if(data.selected && data.selected!==provider) onProviderChange(data.selected);
    } catch(e) { setStatus(e.message); }
  }

  useEffect(()=>{ refresh(); },[]);

  async function choose(value) {
    setBusy(true); setStatus("");
    try {
      const response=await fetch(API+"/api/ai/providers/select",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({provider:value})});
      const data=await response.json();
      if(!response.ok) throw new Error(data.detail || "Kunne ikke bytte AI-leverandør.");
      onProviderChange(data.selected);
      setStatus("JARVIS bruker nå "+value+".");
      await refresh();
    } catch(e) { setStatus(e.message); }
    finally { setBusy(false); }
  }

  async function saveKey(e) {
    e.preventDefault(); setBusy(true); setStatus("");
    try {
      const response=await fetch(API+"/api/ai/providers/claude-key",{method:"PUT",headers:{"Content-Type":"application/json"},body:JSON.stringify({api_key:key})});
      const data=await response.json();
      if(!response.ok) throw new Error(data.detail || "Kunne ikke lagre nøkkelen.");
      setKey(""); setStatus(data.message || "Claude er koblet til."); await refresh();
    } catch(e) { setStatus(e.message); }
    finally { setBusy(false); }
  }

  async function removeKey() {
    if(!window.confirm("Vil du fjerne Claude-nøkkelen fra Windows Credential Manager?")) return;
    try {
      const response=await fetch(API+"/api/ai/providers/claude-key",{method:"DELETE"});
      const data=await response.json();
      if(!response.ok) throw new Error(data.detail || "Kunne ikke fjerne nøkkelen.");
      setStatus("Claude-nøkkelen er fjernet."); await refresh();
    } catch(e) { setStatus(e.message); }
  }

  const current=providers.find(item=>item.id===provider);
  return <section className="models-card ai-core-panel">
    <div className="section-heading"><div><span className="eyebrow">JARVIS AI CORE</span><h2>Modellhub</h2></div><button className="secondary-button" onClick={refresh}>Oppdater</button></div>
    <p className="muted">Velg hvilken AI som skal svare i JARVIS. JARVIS beholder samme oppgaveplanlegger, hukommelse og sikkerhetsregler uansett leverandør.</p>
    <div className="ai-provider-grid">{providers.map(item=><article className={"ai-provider-card"+(item.id===provider?" active":"")} key={item.id}>
      <div className="ai-provider-title"><strong>{item.name}</strong><span className={item.configured?"provider-online":"provider-offline"}>{item.configured?"Tilkoblet":"Ikke tilkoblet"}</span></div>
      <small>{item.detail}</small>
      {item.id==="ollama" && <small>{(item.models||[]).slice(0,5).join(", ") || "Ingen modeller funnet"}</small>}
      <button className={item.id===provider?"selected-button":"secondary-button"} disabled={busy || !item.configured} onClick={()=>choose(item.id)}>{item.id===provider?"Valgt":"Bruk denne AI-en"}</button>
    </article>)}</div>
    <div className="ai-provider-settings">
      <h3>Claude API</h3>
      <p className="muted">Nøkkelen lagres i Windows Credential Manager – ikke i GitHub, SQLite eller nettleserlagring. Claude API kan medføre kostnader.</p>
      <form className="model-form" onSubmit={saveKey}>
        <input type="password" autoComplete="new-password" value={key} onChange={e=>setKey(e.target.value)} placeholder="Lim inn Claude API-nøkkel" aria-label="Claude API-nøkkel"/>
        <button type="submit" disabled={busy || !key.trim()}>Lagre sikkert</button>
      </form>
      {providers.find(item=>item.id==="claude")?.configured && <button className="delete-button" onClick={removeKey}>Fjern Claude-nøkkel</button>}
    </div>
    <div className="ai-provider-settings">
      <h3>Modellvalg</h3>
      <p className="muted">Valgfritt modellnavn for Claude eller Codex. La feltet stå tomt for standardmodell. Ollama bruker modellen som allerede er valgt i Modellbiblioteket.</p>
      <input value={model} onChange={e=>onModelChange(e.target.value)} placeholder="Standardmodell" aria-label="Modellnavn"/>
    </div>
    {providers.find(item=>item.id==="codex")?.available && !providers.find(item=>item.id==="codex")?.configured && <p className="privacy-note">Codex CLI er funnet, men ikke logget inn. Åpne PowerShell og kjør <code>codex login</code>, og fullfør innloggingen i nettleseren.</p>}
    {!providers.find(item=>item.id==="codex")?.available && <p className="privacy-note">For Codex trenger PC-en Codex CLI installert og logget inn med ChatGPT-kontoen din. JARVIS bruker den offisielle lokale Codex-integrasjonen.</p>}
    {status && <p className="model-status" role="status">{status}</p>}
    {current && <p className="privacy-note">Aktiv leverandør: {current.name}. Alle PC-handlinger må fortsatt gå gjennom JARVIS sine godkjenninger.</p>}
  </section>;
}
