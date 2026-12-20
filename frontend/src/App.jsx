import { useEffect, useState } from "react";

const API = "http://127.0.0.1:8000";

export default function App() {
  const [message, setMessage] = useState("");
  const [messages, setMessages] = useState([
    { role: "assistant", content: "Hei! Jeg er JARVIS. Hva skal vi jobbe med?" },
  ]);
  const [status, setStatus] = useState("Sjekker tilkobling…");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    fetch(`${API}/api/health`)
      .then((r) => {
        if (!r.ok) throw new Error("Backend utilgjengelig");
        return r.json();
      })
      .then((data) => setStatus(`Tilkoblet · ${data.model}`))
      .catch(() => setStatus("Backend ikke startet"));
  }, []);

  async function sendMessage(event) {
    event.preventDefault();
    const text = message.trim();
    if (!text || busy) return;

    setMessages((items) => [...items, { role: "user", content: text }]);
    setMessage("");
    setBusy(true);
    try {
      const response = await fetch(`${API}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Noe gikk galt");
      setMessages((items) => [...items, { role: "assistant", content: data.reply }]);
      setStatus(`Tilkoblet · ${data.model}`);
    } catch (error) {
      setMessages((items) => [...items, { role: "assistant", content: `Feil: ${error.message}` }]);
      setStatus("Tilkoblingsfeil");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="shell">
      <aside className="sidebar">
        <div className="brand"><span className="brand-mark">J</span><div><strong>JARVIS</strong><small>PERSONAL AI</small></div></div>
        <div className="nav-label">ARBEIDSOMRÅDE</div>
        <button className="nav-item active">⌂ <span>Oversikt</span></button>
        <button className="nav-item" disabled>◉ <span>Automatisering</span></button>
        <button className="nav-item" disabled>▤ <span>Filer</span></button>
        <button className="nav-item" disabled>✉ <span>Kommunikasjon</span></button>
        <div className="sidebar-bottom"><span className="status-dot" /> Lokal AI · Privat på PC-en</div>
      </aside>

      <section className="main-panel">
        <header className="topbar"><div><span className="eyebrow">PERSONLIG ASSISTENT</span><h1>Kontrollsenter</h1></div><div className="connection"><span className="status-dot" />{status}</div></header>
        <section className="welcome-card"><div><span className="eyebrow">JARVIS CORE · VERSJON 0.1</span><h2>Hva skal vi få gjort?</h2><p>Din lokale AI-assistent. Flere funksjoner bygges inn steg for steg.</p></div><div className="orb"><span /></div></section>
        <section className="chat-card">
          <div className="section-heading"><div><span className="eyebrow">SAMTALE</span><h2>Snakk med JARVIS</h2></div><span className="model-tag">OLLAMA</span></div>
          <div className="messages" aria-live="polite">{messages.map((item, index) => <div className={`message ${item.role}`} key={index}><span className="message-label">{item.role === "user" ? "DEG" : "JARVIS"}</span><p>{item.content}</p></div>)}{busy && <div className="message assistant"><span className="message-label">JARVIS</span><p className="thinking">Tenker…</p></div>}</div>
          <form className="composer" onSubmit={sendMessage}><input value={message} onChange={(e) => setMessage(e.target.value)} placeholder="Skriv en melding til JARVIS…" aria-label="Melding til JARVIS" /><button type="submit" disabled={busy || !message.trim()}>{busy ? "…" : "Send"}</button></form>
          <p className="privacy-note">JARVIS bruker Ollama lokalt. Handlinger på PC-en krever egne tillatelser.</p>
        </section>
      </section>
    </main>
  );
}
