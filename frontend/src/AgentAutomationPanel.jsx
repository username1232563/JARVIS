import { useEffect, useState } from "react";

const API = "http://127.0.0.1:8000";

async function request(path, options = {}) {
  const response = await fetch(API + path, options);
  const data = response.headers.get("content-type")?.includes("application/json") ? await response.json() : null;
  if (!response.ok) throw new Error(data?.detail || "Forespørselen feilet.");
  return data;
}

export default function AgentAutomationPanel() {
  const [goal,setGoal] = useState("");
  const [plan,setPlan] = useState([]);
  const [schedules,setSchedules] = useState([]);
  const [drafts,setDrafts] = useState([]);
  const [tasks,setTasks] = useState([]);
  const [screen,setScreen] = useState("");
  const [screenDescription,setScreenDescription] = useState("");
  const [scheduleTitle,setScheduleTitle] = useState("Åpne nettside");
  const [scheduleUrl,setScheduleUrl] = useState("https://");
  const [scheduleAt,setScheduleAt] = useState("");
  const [repeat,setRepeat] = useState("none");
  const [platform,setPlatform] = useState("tiktok");
  const [videoPath,setVideoPath] = useState("");
  const [caption,setCaption] = useState("");
  const [hashtags,setHashtags] = useState("");
  const [status,setStatus] = useState("");
  const [busy,setBusy] = useState(false);

  async function refresh() {
    try {
      const [s,d,t] = await Promise.all([
        request("/api/schedules"), request("/api/social/drafts"), request("/api/tasks")
      ]);
      setSchedules(s.schedules || []);
      setDrafts(d.drafts || []);
      setTasks((t.tasks || []).filter(item => ["browser_open_url","pc_click","pc_type","pc_hotkey","launch_app","open_folder"].includes(item.task_type)).slice(0,20));
    } catch(e) { setStatus(e.message); }
  }
  useEffect(() => { refresh(); }, []);

  async function makePlan(e) {
    e.preventDefault(); setBusy(true); setStatus(""); setPlan([]);
    try {
      const data = await request("/api/agent/plan",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({goal})});
      setPlan(data.tasks || []); setStatus(data.message || "Plan klar."); await refresh();
    } catch(e) { setStatus(e.message); }
    finally { setBusy(false); }
  }

  async function taskAction(id,action) {
    try {
      const data = await request("/api/tasks/"+id+"/"+action,{method:"POST"});
      setStatus(data.task?.result || (action === "approve" ? "Handlingen ble utført." : "Oppgaven ble avbrutt."));
      await refresh();
    } catch(e) { setStatus(e.message); }
  }

  async function captureScreen() {
    setBusy(true); setStatus(""); setScreenDescription("");
    try {
      const response = await fetch(API+"/api/screen/capture");
      if(!response.ok) { const d=await response.json(); throw new Error(d.detail || "Skjermbildet kunne ikke hentes."); }
      const blob=await response.blob();
      setScreen(URL.createObjectURL(blob));
      setStatus("Skjermbildet er hentet lokalt.");
    } catch(e) { setStatus(e.message); }
    finally { setBusy(false); }
  }

  async function analyzeScreen() {
    setBusy(true); setStatus("");
    try {
      const data=await request("/api/screen/analyze",{method:"POST"});
      setScreenDescription(data.description || "");
      setStatus("Skjermen er analysert av "+data.model+".");
    } catch(e) { setStatus(e.message); }
    finally { setBusy(false); }
  }

  async function saveSchedule(e) {
    e.preventDefault(); setStatus("");
    try {
      if(!scheduleAt) throw new Error("Velg dato og klokkeslett.");
      const data=await request("/api/schedules",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({
        title:scheduleTitle,task_type:"browser_open_url",payload:{url:scheduleUrl},run_at:new Date(scheduleAt).toISOString(),repeat_rule:repeat
      })});
      setStatus("Oppgaven er planlagt. Når tidspunktet kommer, havner den i godkjenningskøen.");
      await refresh();
    } catch(e) { setStatus(e.message); }
  }

  async function cancelSchedule(id) {
    try { await request("/api/schedules/"+id+"/cancel",{method:"POST"}); setStatus("Planleggingen er avbrutt."); await refresh(); }
    catch(e) { setStatus(e.message); }
  }

  async function saveDraft(e) {
    e.preventDefault(); setStatus("");
    try {
      await request("/api/social/drafts",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({platform,video_path:videoPath,caption,hashtags})});
      setStatus("Utkastet er lagret lokalt. TikTok-publisering er ikke koblet til ennå.");
      setVideoPath(""); setCaption(""); setHashtags(""); await refresh();
    } catch(e) { setStatus(e.message); }
  }

  async function deleteDraft(id) {
    try { await request("/api/social/drafts/"+id,{method:"DELETE"}); await refresh(); }
    catch(e) { setStatus(e.message); }
  }

  return <section className="models-card automation-hub">
    <div className="section-heading"><div><span className="eyebrow">AUTONOMY ENGINE · 01–05</span><h2>Agent, skjerm og automatisering</h2></div><button className="secondary-button" onClick={refresh}>Oppdater</button></div>
    <p className="muted">JARVIS lager planer med den lokale AI-modellen. Alle handlinger går via tillatelser og må godkjennes før de utføres.</p>

    <div className="automation-block">
      <h3>1 · AI Agent Engine</h3>
      <form className="automation-form" onSubmit={makePlan}>
        <textarea value={goal} onChange={e=>setGoal(e.target.value)} maxLength={2000} placeholder="Beskriv hva du vil at JARVIS skal gjøre på PC-en…" />
        <button type="submit" disabled={busy || !goal.trim()}>{busy ? "Lager plan…" : "Lag oppgaveplan"}</button>
      </form>
      {plan.length>0 && <div className="model-list">{plan.map(task=><div className="model-row" key={task.id}><div><strong>{task.title}</strong><small>Venter på godkjenning</small></div><button className="selected-button" onClick={()=>taskAction(task.id,"approve")}>Godkjenn</button></div>)}</div>}
    </div>

    <div className="automation-block">
      <h3>2 · Skjermforståelse</h3>
      <p className="muted">Skjermbildet leses lokalt. Analyse krever at aktiv Ollama-modell støtter bilder.</p>
      <div className="automation-actions"><button className="secondary-button" onClick={captureScreen} disabled={busy}>Ta skjermbilde</button><button className="selected-button" onClick={analyzeScreen} disabled={busy}>Analyser med AI</button></div>
      {screen && <img className="screen-preview" src={screen} alt="Skjermbilde fra PC-en" />}
      {screenDescription && <div className="screen-description">{screenDescription}</div>}
    </div>

    <div className="automation-block">
      <h3>3 · Nettleser og PC-automatisering</h3>
      <p className="muted">Agenten kan foreslå nettadresser, museklikk, tekst og hurtigtaster. Handlingene blir lagt i oppgavekøen.</p>
      <div className="model-list">{tasks.filter(t=>t.status==="awaiting_approval").map(task=><div className="model-row" key={task.id}><div><strong>{task.title}</strong><small>{task.task_type} · venter på godkjenning</small></div><div className="model-actions"><button className="selected-button" onClick={()=>taskAction(task.id,"approve")}>Godkjenn</button><button className="delete-button" onClick={()=>taskAction(task.id,"cancel")}>Avbryt</button></div></div>)}{tasks.filter(t=>t.status==="awaiting_approval").length===0 && <p className="muted">Ingen agenthandlinger venter.</p>}</div>
    </div>

    <div className="automation-block">
      <h3>4 · Oppgaveplanlegger</h3>
      <form className="automation-form" onSubmit={saveSchedule}>
        <input value={scheduleTitle} onChange={e=>setScheduleTitle(e.target.value)} maxLength={160} placeholder="Oppgavenavn" />
        <input value={scheduleUrl} onChange={e=>setScheduleUrl(e.target.value)} type="url" required placeholder="https://..." />
        <input value={scheduleAt} onChange={e=>setScheduleAt(e.target.value)} type="datetime-local" required />
        <select value={repeat} onChange={e=>setRepeat(e.target.value)}><option value="none">Én gang</option><option value="daily">Hver dag</option><option value="weekly">Hver uke</option></select>
        <button type="submit">Planlegg oppgave</button>
      </form>
      <p className="privacy-note">Når oppgaven forfaller, blir den lagt i godkjenningskøen. Den åpner ikke nettsiden uten at du godkjenner.</p>
      <div className="model-list">{schedules.map(job=><div className="model-row" key={job.id}><div><strong>{job.title}</strong><small>{new Date(job.run_at).toLocaleString("no-NO")} · {job.repeat_rule==="none"?"Én gang":job.repeat_rule==="daily"?"Daglig":"Ukentlig"} · {job.enabled?"Aktiv":"Avsluttet"}</small></div>{job.enabled && <button className="delete-button" onClick={()=>cancelSchedule(job.id)}>Avbryt</button>}</div>)}{schedules.length===0 && <p className="muted">Ingen planlagte oppgaver.</p>}</div>
    </div>

    <div className="automation-block">
      <h3>5 · TikTok og sosiale medier</h3>
      <p className="muted">Lagre videoutkast, tekst og hashtags. Direkte publisering krever TikTok sin offisielle API-tilgang og OAuth-kontokobling, som ikke er satt opp ennå.</p>
      <form className="automation-form" onSubmit={saveDraft}>
        <select value={platform} onChange={e=>setPlatform(e.target.value)}><option value="tiktok">TikTok</option><option value="youtube_shorts">YouTube Shorts</option><option value="instagram_reels">Instagram Reels</option></select>
        <input value={videoPath} onChange={e=>setVideoPath(e.target.value)} placeholder="Full filbane til videoen på PC-en" required />
        <textarea value={caption} onChange={e=>setCaption(e.target.value)} maxLength={2200} placeholder="Videobeskrivelse…" required />
        <input value={hashtags} onChange={e=>setHashtags(e.target.value)} maxLength={1000} placeholder="#hashtags" />
        <button type="submit">Lagre utkast</button>
      </form>
      <div className="model-list">{drafts.map(draft=><div className="model-row" key={draft.id}><div><strong>{draft.platform.toUpperCase()} · {draft.caption.slice(0,80)}</strong><small>{draft.video_path} · {draft.status}</small></div><button className="delete-button" onClick={()=>deleteDraft(draft.id)}>Slett utkast</button></div>)}{drafts.length===0 && <p className="muted">Ingen utkast ennå.</p>}</div>
    </div>
    {status && <p className="model-status" role="status">{status}</p>}
  </section>;
}
