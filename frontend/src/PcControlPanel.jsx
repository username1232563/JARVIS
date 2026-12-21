import { useEffect, useState } from "react";

const API = "http://127.0.0.1:8000";

export default function PcControlPanel() {
  const [permissions, setPermissions] = useState([]);
  const [pc, setPc] = useState(null);
  const [tasks, setTasks] = useState([]);
  const [kind, setKind] = useState("click");
  const [x, setX] = useState("500");
  const [y, setY] = useState("350");
  const [text, setText] = useState("");
  const [keys, setKeys] = useState("ctrl, s");
  const [status, setStatus] = useState("");

  async function refresh() {
    try {
      const [p, c, t] = await Promise.all([
        fetch(API + "/api/permissions").then(r => r.json()),
        fetch(API + "/api/pc-control/status").then(r => r.json()),
        fetch(API + "/api/tasks").then(r => r.json())
      ]);
      setPermissions(p.permissions || []);
      setPc(c);
      setTasks((t.tasks || []).filter(task => task.task_type.startsWith("pc_")).slice(0, 12));
    } catch { setStatus("Kunne ikke koble til JARVIS-kontrollsenteret."); }
  }

  useEffect(() => { refresh(); }, []);

  async function permission(id, enabled) {
    try {
      const r = await fetch(API + "/api/permissions/" + id, {
        method: "POST", headers: {"Content-Type":"application/json"},
        body: JSON.stringify({enabled})
      });
      const d = await r.json();
      if (!r.ok) throw new Error(d.detail || "Kunne ikke endre tillatelse.");
      setStatus(enabled ? "Tillatelsen ble godkjent." : "Tillatelsen ble tilbakekalt.");
      await refresh();
    } catch (e) { setStatus(e.message); }
  }

  async function control(path) {
    try {
      const r = await fetch(API + path, {method:"POST"});
      const d = await r.json();
      if (!r.ok) throw new Error(d.detail || "Handlingen feilet.");
      setPc(d);
      setStatus(path.endsWith("/stop") ? "STOPP aktivert. Ingen nye PC-handlinger kan utføres." : "PC-kontroll er aktivert.");
      await refresh();
    } catch (e) { setStatus(e.message); }
  }

  async function queueAction(event) {
    event.preventDefault();
    let action = {kind};
    if (kind === "click") action = {...action, x:Number(x), y:Number(y)};
    if (kind === "type") action = {...action, text};
    if (kind === "hotkey") action = {...action, keys:keys.split(",").map(k => k.trim()).filter(Boolean)};
    try {
      const r = await fetch(API + "/api/pc-control/tasks", {
        method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(action)
      });
      const d = await r.json();
      if (!r.ok) throw new Error(d.detail || "Kunne ikke opprette oppgave.");
      setStatus("PC-handlingen ligger i Oppgaver og venter på din godkjenning.");
      setText("");
      await refresh();
    } catch (e) { setStatus(e.message); }
  }

  async function approve(id) {
    try {
      const r = await fetch(API + "/api/tasks/" + id + "/approve", {method:"POST"});
      const d = await r.json();
      if (!r.ok) throw new Error(d.detail || "Handlingen ble ikke utført.");
      setStatus(d.task?.result || "Handlingen er fullført.");
      await refresh();
    } catch (e) { setStatus(e.message); }
  }

  async function cancel(id) {
    await fetch(API + "/api/tasks/" + id + "/cancel", {method:"POST"});
    await refresh();
  }

  return <section className="models-card pc-control-panel">
    <div className="section-heading"><div><span className="eyebrow">JARVIS AUTONOMY · ADMIN CONTROL</span><h2>PC-kontroll og tillatelser</h2></div><button className="secondary-button" onClick={refresh}>Oppdater</button></div>
    <p className="muted">Alle tilganger er avslått som standard. Selv med tilgang må hver mus-/tastaturhandling godkjennes i oppgavekøen.</p>
    <div className="pc-status-grid">
      <div className="system-metric"><span>PC-KONTROLL</span><strong>{pc?.stopped ? "STOPPET" : "AKTIV"}</strong><small>{pc?.available ? "Input-motor tilgjengelig" : "Input-motor ikke installert"}</small></div>
      <div className="system-metric"><span>SKJERM</span><strong>{pc?.screen?.width || "—"} × {pc?.screen?.height || "—"}</strong><small>Oppløsning registrert lokalt</small></div>
    </div>
    <div className="pc-stop-row"><button className="stop-button" onClick={() => control("/api/pc-control/stop")}>STOPP ALL PC-KONTROLL</button>{pc?.stopped ? <button className="selected-button" disabled={!pc?.permission_granted || !pc?.available} onClick={() => control("/api/pc-control/resume")}>Start PC-kontroll</button> : <button className="delete-button" onClick={() => control("/api/pc-control/stop")}>Pause</button>}</div>
    <div className="model-list">{permissions.map(p => <div className="model-row" key={p.id}><div><strong>{p.name} · {p.granted ? "Godkjent" : "Ikke godkjent"}</strong><small>{p.description}</small></div><button className={p.granted ? "delete-button" : "selected-button"} onClick={() => permission(p.id, !p.granted)}>{p.granted ? "Tilbakekall" : "Godkjenn tilgang"}</button></div>)}</div>
    <form className="pc-action-form" onSubmit={queueAction}>
      <strong>Opprett en virtuell PC-handling</strong>
      <select value={kind} onChange={e => setKind(e.target.value)}><option value="click">Klikk med mus</option><option value="type">Skriv tekst</option><option value="hotkey">Hurtigtast</option></select>
      {kind === "click" && <div className="pc-input-pair"><input value={x} onChange={e => setX(e.target.value)} type="number" min="0" placeholder="X" /><input value={y} onChange={e => setY(e.target.value)} type="number" min="0" placeholder="Y" /></div>}
      {kind === "type" && <input value={text} onChange={e => setText(e.target.value)} maxLength={500} placeholder="Tekst JARVIS skal skrive" />}
      {kind === "hotkey" && <input value={keys} onChange={e => setKeys(e.target.value)} placeholder="ctrl, s" />}
      <button type="submit" disabled={!pc?.permission_granted || pc?.stopped || !pc?.available}>Legg i godkjenningskø</button>
    </form>
    <div className="audit-panel"><strong>PC-handlinger som venter</strong><div className="model-list">{tasks.map(task => <div className="model-row" key={task.id}><div><strong>{task.title}</strong><small>{task.status === "awaiting_approval" ? "Venter på godkjenning" : task.result || task.status}</small></div>{task.status === "awaiting_approval" && <div className="model-actions"><button className="selected-button" onClick={() => approve(task.id)}>Godkjenn</button><button className="delete-button" onClick={() => cancel(task.id)}>Avbryt</button></div>}</div>)}{tasks.length === 0 && <p className="muted">Ingen PC-handlinger i køen.</p>}</div></div>
    {status && <p className="model-status" role="status">{status}</p>}
    <p className="privacy-note">Sikkerhetsregel: JARVIS kan ikke kjøre shell-kommandoer eller vilkårlig kode. Flytt musen til øvre venstre hjørne for PyAutoGUI sin nødstopp.</p>
  </section>;
}
