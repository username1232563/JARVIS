import { useEffect, useRef, useState } from "react";
import PcControlPanel from "./PcControlPanel.jsx";
import AgentAutomationPanel from "./AgentAutomationPanel.jsx";
import AIProviderPanel from "./AIProviderPanel.jsx";

const API = "http://127.0.0.1:8000";

function taskSummary(task) {
  try {
    const payload = JSON.parse(task.payload || "{}");
    return payload.content || payload.filename || payload.app_name || payload.app_id || payload.folder_name || payload.folder_id || "";
  } catch {
    return "";
  }
}

export default function App() {
  const [message, setMessage] = useState("");
  const activeChatRequest = useRef(null);
  const chatInputRef = useRef(null);
  const [messages, setMessages] = useState(() => {
    const fallback = [{ role: "assistant", content: "Hei! Jeg er JARVIS. Hva skal vi jobbe med?" }];
    try {
      const stored = JSON.parse(localStorage.getItem("jarvis-chat-history") || "[]");
      if (!Array.isArray(stored)) return fallback;
      const safe = stored
        .filter((item) => item && ["user", "assistant"].includes(item.role) && typeof item.content === "string")
        .slice(-100)
        .map((item) => ({ role: item.role, content: item.content.slice(0, 6000) }));
      return safe.length ? safe : fallback;
    } catch {
      return fallback;
    }
  });
  const [status, setStatus] = useState("Sjekker Ollama…");
  const [busy, setBusy] = useState(false);
  const [responseTiming, setResponseTiming] = useState(null);
  const [models, setModels] = useState([]);
  const [activeModel, setActiveModel] = useState("gpt-oss:20b");
  const [aiProvider, setAiProvider] = useState("ollama");
  const [aiModel, setAiModel] = useState("");
  const [modelName, setModelName] = useState("");
  const [modelStatus, setModelStatus] = useState("");
  const [pulling, setPulling] = useState(false);
  const [progress, setProgress] = useState(0);
  const [showModels, setShowModels] = useState(false);
  const [showMemory, setShowMemory] = useState(false);
  const [memoryNotes, setMemoryNotes] = useState([]);
  const [memoryDraft, setMemoryDraft] = useState("");
  const [memoryStatus, setMemoryStatus] = useState("");
  const [showTasks, setShowTasks] = useState(false);
  const [tasks, setTasks] = useState([]);
  const [taskDraft, setTaskDraft] = useState("");
  const [taskStatus, setTaskStatus] = useState("");
  const [approvedApps, setApprovedApps] = useState([]);
  const [approvedFolders, setApprovedFolders] = useState([]);
  const [showSkills, setShowSkills] = useState(false);
  const [skills, setSkills] = useState([]);
  const [skillStatus, setSkillStatus] = useState("");
  const [auditEvents, setAuditEvents] = useState([]);
  const [showFiles, setShowFiles] = useState(false);
  const [showSystem, setShowSystem] = useState(false);
  const [systemInfo, setSystemInfo] = useState(null);
  const [systemStatus, setSystemStatus] = useState("");
  const [files, setFiles] = useState([]);
  const [fileSearchQuery, setFileSearchQuery] = useState("");
  const [fileSearchResults, setFileSearchResults] = useState([]);
  const [fileName, setFileName] = useState("");
  const [fileDraft, setFileDraft] = useState("");
  const [fileStatus, setFileStatus] = useState("");
  const [selectedFile, setSelectedFile] = useState(null);
  const [showVoice, setShowVoice] = useState(false);
  const [voices, setVoices] = useState([]);
  const [selectedVoice, setSelectedVoice] = useState("");
  const [voiceStatusMessage, setVoiceStatusMessage] = useState("");
  const [voiceStudioStatus, setVoiceStudioStatus] = useState(null);
  const [voiceStudioProfile, setVoiceStudioProfile] = useState("");
  const [voiceStudioEnabled, setVoiceStudioEnabled] = useState(false);
  const [voiceStudioMessage, setVoiceStudioMessage] = useState("");
  const [voiceInputStatus, setVoiceInputStatus] = useState("Klargjør lokal talegjenkjenning…");
  const [voiceInputInfo, setVoiceInputInfo] = useState(null);
  const [isRecording, setIsRecording] = useState(false);
  const [isTranscribing, setIsTranscribing] = useState(false);
  const mediaRecorderRef = useRef(null);
  const recordingStreamRef = useRef(null);
  const recordingTimeoutRef = useRef(null);
  const [memorySearchQuery, setMemorySearchQuery] = useState("");
  const [extensionCatalog, setExtensionCatalog] = useState([]);
  const [extensionQuery, setExtensionQuery] = useState("");
  const [extensionStatusFilter, setExtensionStatusFilter] = useState("all");
  const [runningModels, setRunningModels] = useState([]);
  const [dashboardHealth, setDashboardHealth] = useState(null);
  const [dashboardTasks, setDashboardTasks] = useState([]);
  const [dashboardSkills, setDashboardSkills] = useState([]);
  const [dashboardSystem, setDashboardSystem] = useState(null);
  const [dashboardStatus, setDashboardStatus] = useState("");

  async function refreshModels() {
    try {
      const response = await fetch(`${API}/api/models`);
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Kunne ikke hente modeller");
      setModels(data.models || []);
      setActiveModel(data.active_model || "Ukjent");
      setStatus("Ollama tilkoblet");
      fetch(API + "/api/models/runtime").then((response) => response.ok ? response.json() : null).then((data) => { if (data) setRunningModels(data.running || []); }).catch(() => setRunningModels([]));
    } catch { setStatus("Ollama er ikke tilgjengelig"); setModels([]); setRunningModels([]); }
  }

  async function loadVoices() {
    try {
      const response = await fetch(API + "/api/voice/voices");
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Kunne ikke hente stemmer");
      setVoices(data.voices || []);
      setSelectedVoice(data.selected_voice || "");
      setVoiceStatusMessage((data.voices || []).length ? "Lokale Windows-stemmer er klare." : "Ingen Windows-stemmer ble funnet.");
    } catch (error) { setVoiceStatusMessage(error.message); }
  }

  async function loadVoiceStudio() {
    try {
      const response = await fetch(API + "/api/voice/voicestudio/status");
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Kunne ikke hente VoiceStudio-status");
      setVoiceStudioStatus(data);
      setVoiceStudioProfile(data.profile_id || "");
      setVoiceStudioEnabled(Boolean(data.enabled));
      setVoiceStudioMessage(data.available ? "VoiceStudio er tilkoblet lokalt." : "VoiceStudio er ikke startet eller installert ennå.");
    } catch (error) {
      setVoiceStudioMessage(error.message);
    }
  }

  async function saveVoiceStudioSettings() {
    try {
      const response = await fetch(API + "/api/voice/voicestudio/settings", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ profile_id: voiceStudioProfile, enabled: voiceStudioEnabled })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Kunne ikke lagre VoiceStudio-oppsett");
      setVoiceStudioMessage("VoiceStudio-oppsettet er lagret.");
      await loadVoiceStudio();
    } catch (error) {
      setVoiceStudioMessage(error.message);
    }
  }

  async function speakWithVoiceStudio(text) {
    const response = await fetch(API + "/api/voice/voicestudio/speak", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: text.slice(0, 2500) })
    });
    if (!response.ok) {
      const data = await response.json().catch(() => ({}));
      throw new Error(data.detail || "VoiceStudio kunne ikke lage lyd.");
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const audio = new Audio(url);
    audio.onended = () => URL.revokeObjectURL(url);
    audio.onerror = () => URL.revokeObjectURL(url);
    await audio.play();
  }

  async function loadVoiceInputStatus() {
    try {
      const response = await fetch(API + "/api/voice/input/status");
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Kunne ikke hente mikrofonstatus");
      setVoiceInputInfo(data);
      setVoiceInputStatus(data.model_downloaded ? "Norsk og engelsk talegjenkjenning er klar offline." : "Første bruk laster ned en lokal talemodell på omtrent 145 MB. Etterpå fungerer den offline.");
    } catch (error) {
      setVoiceInputStatus(error.message);
    }
  }

  async function startVoiceCapture() {
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      setVoiceInputStatus("Denne enheten eller nettleseren støtter ikke lokal mikrofonopptak.");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
      recordingStreamRef.current = stream;
      const mimeType = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4"].find((type) => MediaRecorder.isTypeSupported(type));
      const recorder = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream);
      const chunks = [];
      recorder.ondataavailable = (event) => { if (event.data?.size) chunks.push(event.data); };
      recorder.onstop = async () => {
        stream.getTracks().forEach((track) => track.stop());
        recordingStreamRef.current = null;
        mediaRecorderRef.current = null;
        setIsRecording(false);
        if (recordingTimeoutRef.current) window.clearTimeout(recordingTimeoutRef.current);
        if (!chunks.length) { setVoiceInputStatus("Jeg fikk ikke noe lyd. Prøv igjen."); return; }
        const blob = new Blob(chunks, { type: recorder.mimeType || "audio/webm" });
        const form = new FormData();
        form.append("file", blob, recorder.mimeType.includes("mp4") ? "jarvis-audio.mp4" : "jarvis-audio.webm");
        setIsTranscribing(true);
        setVoiceInputStatus("Gjør tale om til tekst lokalt på PC-en…");
        try {
          const response = await fetch(API + "/api/voice/transcribe", { method: "POST", body: form });
          const data = await response.json();
          if (!response.ok) throw new Error(data.detail || "Kunne ikke tolke talen.");
          setMessage((current) => current ? current + " " + data.text : data.text);
          const language = data.language === "no" ? "norsk" : data.language === "en" ? "engelsk" : (data.language || "ukjent språk");
          setVoiceInputStatus("Tale gjenkjent (" + language + "). Teksten er lagt i meldingsfeltet.");
          loadVoiceInputStatus();
        } catch (error) {
          setVoiceInputStatus(error.message);
        } finally {
          setIsTranscribing(false);
        }
      };
      mediaRecorderRef.current = recorder;
      recorder.start();
      setIsRecording(true);
      setVoiceInputStatus("JARVIS lytter. Trykk Stopp når du er ferdig.");
      recordingTimeoutRef.current = window.setTimeout(() => {
        if (mediaRecorderRef.current?.state === "recording") mediaRecorderRef.current.stop();
      }, 45000);
    } catch (error) {
      setVoiceInputStatus(error.name === "NotAllowedError" ? "Mikrofontilgang ble avslått. Tillat mikrofon for JARVIS i Windows." : "Kunne ikke starte mikrofonen: " + error.message);
    }
  }

  function stopVoiceCapture() {
    if (recordingTimeoutRef.current) window.clearTimeout(recordingTimeoutRef.current);
    if (mediaRecorderRef.current?.state === "recording") mediaRecorderRef.current.stop();
  }

  async function chooseVoice(voiceId) {
    try {
      const response = await fetch(API + "/api/voice/selection", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ voice_id: voiceId }) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Kunne ikke velge stemme");
      setSelectedVoice(voiceId);
      setVoiceStatusMessage("Stemmevalget er lagret lokalt.");
    } catch (error) { setVoiceStatusMessage(error.message); }
  }

  async function searchMemory(event) {
    event.preventDefault();
    const query = memorySearchQuery.trim();
    if (!query) { loadMemory(); return; }
    try {
      const response = await fetch(API + "/api/memory/search?q=" + encodeURIComponent(query));
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Kunne ikke søke i hukommelsen");
      setMemoryNotes(data.notes || []);
      setMemoryStatus((data.notes || []).length + " treff.");
    } catch (error) { setMemoryStatus(error.message); }
  }

  useEffect(() => { refreshModels(); loadMemory(); loadTasks(); loadVoices(); loadVoiceInputStatus(); loadDashboard(); }, []);
  useEffect(() => {
    const timer = window.setInterval(loadDashboard, 30000);
    return () => window.clearInterval(timer);
  }, []);

  async function loadDashboard() {
    setDashboardStatus("");
    const [healthResult, runtimeResult, tasksResult, skillsResult, catalogResult] = await Promise.allSettled([
      fetch(API + "/api/health").then((response) => response.json()),
      fetch(API + "/api/models/runtime").then((response) => response.ok ? response.json() : null),
      fetch(API + "/api/tasks").then((response) => response.ok ? response.json() : null),
      fetch(API + "/api/skills").then((response) => response.ok ? response.json() : null),
      fetch(API + "/api/extensions/catalog").then((response) => response.ok ? response.json() : null)
    ]);
    if (healthResult.status === "fulfilled") {
      setDashboardHealth(healthResult.value);
      if (healthResult.value?.model) setActiveModel(healthResult.value.model);
      setStatus(healthResult.value?.ollama === "connected" ? "Ollama tilkoblet" : "Ollama er ikke tilgjengelig");
    }
    if (runtimeResult.status === "fulfilled" && runtimeResult.value) setRunningModels(runtimeResult.value.running || []);
    if (tasksResult.status === "fulfilled" && tasksResult.value) setDashboardTasks(tasksResult.value.tasks || []);
    if (skillsResult.status === "fulfilled" && skillsResult.value) {
      const available = skillsResult.value.skills || [];
      setDashboardSkills(available);
      if (available.some((skill) => skill.id === "pc_status" && skill.enabled)) {
        try {
          const response = await fetch(API + "/api/system/status");
          const data = await response.json();
          if (response.ok) setDashboardSystem(data);
          else setDashboardStatus(data.detail || "PC-status er ikke tilgjengelig.");
        } catch { setDashboardStatus("Kunne ikke hente PC-status."); }
      } else {
        setDashboardSystem(null);
      }
    }
    if (catalogResult.status === "fulfilled" && catalogResult.value) setExtensionCatalog(catalogResult.value.extensions || []);
  }


  useEffect(() => {
    function handleShortcuts(event) {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        chatInputRef.current?.focus();
      }
      if (event.key === "Escape" && busy) activeChatRequest.current?.abort();
    }
    window.addEventListener("keydown", handleShortcuts);
    return () => window.removeEventListener("keydown", handleShortcuts);
  }, [busy]);

  useEffect(() => {
    const saveTimer = window.setTimeout(() => {
      try { localStorage.setItem("jarvis-chat-history", JSON.stringify(messages.slice(-100))); }
      catch { /* Storage can be full or blocked; keep the active chat usable. */ }
    }, 500);
    return () => window.clearTimeout(saveTimer);
  }, [messages]);

  async function loadAudit() {
    try {
      const response = await fetch(API + "/api/audit");
      const data = await response.json();
      if (response.ok) setAuditEvents(data.events || []);
    } catch { setSkillStatus("Kunne ikke hente aktivitetsloggen."); }
  }

  async function loadSkills() {
    try {
      const response = await fetch(API + "/api/skills");
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Kunne ikke hente ferdigheter");
      setSkills(data.skills || []);
      fetch(API + "/api/extensions/catalog").then((response) => response.ok ? response.json() : null).then((catalog) => { if (catalog) setExtensionCatalog(catalog.extensions || []); }).catch(() => setExtensionCatalog([]));
      loadAudit();
    } catch (error) { setSkillStatus(error.message); }
  }

  async function toggleSkill(skill) {
    try {
      const response = await fetch(API + "/api/skills/" + skill.id + "/enabled", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ enabled: !skill.enabled })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Kunne ikke endre ferdighet");
      setSkills((items) => items.map((item) => item.id === skill.id ? data.skill : item));
      if (skill.id === "app_launcher" && data.skill.enabled) loadApprovedApps();
      setSkillStatus(data.skill.name + (data.skill.enabled ? " er aktivert." : " er deaktivert."));
      loadAudit();
    } catch (error) { setSkillStatus(error.message); }
  }

  async function loadSystemStatus() {
    try {
      const response = await fetch(API + "/api/system/status");
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Kunne ikke hente PC-status");
      setSystemInfo(data);
      setSystemStatus("");
    } catch (error) { setSystemStatus(error.message); }
  }

  async function loadFiles() {
    try {
      const response = await fetch(API + "/api/files");
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Kunne ikke hente filer");
      setFiles(data.files || []);
    } catch (error) { setFileStatus(error.message); }
  }
  async function searchFiles(event) {    event.preventDefault();
    const query = fileSearchQuery.trim();
    if (!query) return;
    setFileSearchResults([]);
    try {
      const response = await fetch(API + "/api/files/search?q=" + encodeURIComponent(query));
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Kunne ikke søke i filer");
      setFileSearchResults(data.results || []);
      setFileStatus((data.results || []).length + " treff i JARVIS-arbeidsområdet.");
    } catch (error) { setFileStatus(error.message); }
  }

  async function openFile(name) {
    try {
      const response = await fetch(API + "/api/files/" + encodeURIComponent(name));
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Kunne ikke åpne filen");
      setSelectedFile(data);
    } catch (error) { setFileStatus(error.message); }
  }

  async function requestFile(event) {
    event.preventDefault();
    const filename = fileName.trim();
    const content = fileDraft;
    if (!filename || !content.trim()) return;
    try {
      const response = await fetch(API + "/api/tasks", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ task_type: "create_workspace_file", filename, content })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Kunne ikke opprette filoppgave");
      setFileName(""); setFileDraft("");
      setFileStatus("Filoppgaven er opprettet. Godkjenn den under Oppgaver for å opprette filen.");
      loadTasks();
    } catch (error) { setFileStatus(error.message); }
  }

  async function loadApprovedApps() {
    try {      const response = await fetch(API + "/api/apps");
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Kunne ikke hente programmer");
      setApprovedApps(data.apps || []);
      setTaskStatus("");
    } catch (error) { setTaskStatus(error.message); }
  }

  async function loadApprovedFolders() {
    try {
      const response = await fetch(API + "/api/folders");
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Kunne ikke hente mapper");
      setApprovedFolders(data.folders || []);
    } catch (error) { setTaskStatus(error.message); }
  }

  async function requestFolderOpen(folder) {
    try {
      const response = await fetch(API + "/api/tasks", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ task_type: "open_folder", folder_id: folder.id })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Kunne ikke opprette mappeoppgave");
      setTasks((items) => [data.task, ...items]);
      setTaskStatus(folder.name + " venter på godkjenning.");
    } catch (error) { setTaskStatus(error.message); }
  }

  async function requestAppLaunch(app) {
    try {
      const response = await fetch(API + "/api/tasks", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ task_type: "launch_app", app_id: app.id })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Kunne ikke opprette oppgave");
      setTasks((items) => [data.task, ...items]);
      setTaskStatus(app.name + " venter på godkjenning. Programmet åpnes ikke før du godkjenner.");
    } catch (error) { setTaskStatus(error.message); }
  }

  async function loadTasks() {
    try {
      const response = await fetch(API + "/api/tasks");
      const data = await response.json();
      if (response.ok) setTasks(data.tasks || []);
    } catch { setTaskStatus("Kunne ikke hente oppgaver."); }
  }

  async function createTask(event) {
    event.preventDefault();
    const content = taskDraft.trim();
    if (!content) return;
    try {
      const response = await fetch(API + "/api/tasks", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ task_type: "save_memory_note", content })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Kunne ikke opprette oppgave");
      setTasks((items) => [data.task, ...items]);
      setTaskDraft("");
      setTaskStatus("Oppgaven venter på godkjenning.");
    } catch (error) { setTaskStatus(error.message); }
  }

  async function updateTask(id, action) {
    try {
      const response = await fetch(API + "/api/tasks/" + id + "/" + action, { method: "POST" });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Kunne ikke oppdatere oppgaven");
      setTasks((items) => items.map((item) => item.id === id ? data.task : item));
      setTaskStatus(action === "approve" ? "Oppgaven er utført." : "Oppgaven er avbrutt.");
      if (action === "approve") loadMemory();
    } catch (error) { setTaskStatus(error.message); }
  }

  async function loadMemory() {
    try { const response = await fetch(`${API}/api/memory`); const data = await response.json(); if (response.ok) setMemoryNotes(data.notes || []); }
    catch { setMemoryStatus("Kunne ikke hente hukommelsen."); }
  }

  async function saveMemory(event) {
    event.preventDefault(); const content = memoryDraft.trim(); if (!content) return;
    try { const response = await fetch(`${API}/api/memory`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ content }) }); const data = await response.json(); if (!response.ok) throw new Error(data.detail || "Kunne ikke lagre"); setMemoryNotes((items) => [data.note, ...items]); setMemoryDraft(""); setMemoryStatus("Notatet er lagret lokalt."); }
    catch (error) { setMemoryStatus(error.message); }
  }

  async function updateMemoryMetadata(note) {
    const entered = window.prompt("Etiketter, skilt med komma:", (note.tags || []).join(", "));
    if (entered === null) return;
    const tags = entered.split(",").map((tag) => tag.trim()).filter(Boolean).slice(0, 10);
    try {
      const response = await fetch(API + "/api/memory/" + note.id + "/metadata", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ tags, pinned: !note.pinned })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Kunne ikke oppdatere minnet");
      setMemoryNotes((items) => items.map((item) => item.id === note.id ? data.note : item));
      setMemoryStatus(data.note.pinned ? "Notatet er festet." : "Notatet er oppdatert.");
    } catch (error) { setMemoryStatus(error.message); }
  }

  async function removeMemory(id) {
    try { const response = await fetch(`${API}/api/memory/${id}`, { method: "DELETE" }); const data = await response.json(); if (!response.ok) throw new Error(data.detail || "Kunne ikke slette"); setMemoryNotes((items) => items.filter((item) => item.id !== id)); }
    catch (error) { setMemoryStatus(error.message); }
  }

  function clearChat() {
    if (activeChatRequest.current) activeChatRequest.current.abort();
    activeChatRequest.current = null;
    setMessages([{ role: "assistant", content: "Samtalen er nullstilt. Hva skal vi gjøre nå?" }]);
    setResponseTiming(null);
  }

  function exportChat() {
    const transcript = messages.filter((item) => item.content.trim()).map((item) => (item.role === "user" ? "DEG" : "JARVIS") + "\n" + item.content).join("\n\n");
    const blob = new Blob([transcript + "\n"], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "jarvis-samtale-" + new Date().toISOString().slice(0, 10) + ".txt";
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  }

  function stopGeneration() { activeChatRequest.current?.abort(); }

  async function chooseModel(name) {
    try {
      const response = await fetch(`${API}/api/models/active`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Kunne ikke bytte modell");
      setActiveModel(data.active_model);
      setModelStatus(`Aktiv modell: ${data.active_model}`);
    } catch (error) { setModelStatus(`Feil: ${error.message}`); }
  }

  async function sendMessage(event) {
    event.preventDefault();
    const text = message.trim();
    if (!text || busy) return;
    const history = messages
      .filter((item) => item.role === "user" || item.role === "assistant")
      .slice(-12)
      .map((item) => ({ role: item.role, content: item.content.slice(0, 6000) }));
    setMessages((items) => [...items, { role: "user", content: text }, { role: "assistant", content: "" }]);
    setMessage("");    setBusy(true);
    const controller = new AbortController();
    activeChatRequest.current = controller;
    let accumulated = "";
    const startedAt = performance.now();
    let firstTokenAt = null;
    try {
      const response = await fetch(API + "/api/chat/stream", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text, history, provider: aiProvider, model: aiModel.trim() || null }),
        signal: controller.signal,
      });
      if (!response.ok || !response.body) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail || "Kunne ikke starte samtalen.");
      }
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      const handleLine = (line) => {
        if (!line.trim()) return;        const event = JSON.parse(line);
        if (event.error) throw new Error(event.error);
        if (event.task) {
          setTasks((items) => [event.task, ...items.filter((item) => item.id !== event.task.id)]);
          setDashboardTasks((items) => [event.task, ...items.filter((item) => item.id !== event.task.id)]);
          setTaskStatus("JARVIS foreslo en PC-handling. Godkjenn den under Oppgaver før den utføres.");
        }
        if (typeof event.token === "string") {
          if (firstTokenAt === null) firstTokenAt = performance.now();
          accumulated += event.token;
          setMessages((items) => {
            const next = [...items];
            const last = next.length - 1;
            if (next[last]?.role === "assistant") next[last] = { ...next[last], content: accumulated };
            return next;
          });
        }
      };
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() || "";
        for (const line of lines) handleLine(line);
      }
      buffer += decoder.decode();
      if (buffer.trim()) handleLine(buffer);
      if (!accumulated.trim()) throw new Error("JARVIS returnerte et tomt svar.");
      const finishedAt = performance.now();
      setResponseTiming({ firstTokenMs: Math.round((firstTokenAt || finishedAt) - startedAt), totalMs: Math.round(finishedAt - startedAt) });
    } catch (error) {
      setMessages((items) => {
        const next = [...items];
        const last = next.length - 1;
        if (activeChatRequest.current !== controller) return next;
        if (next[last]?.role === "assistant") next[last] = { ...next[last], content: error.name === "AbortError" ? (accumulated.trim() ? accumulated + "\n\n[Avbrutt]" : "Svar avbrutt.") : "Feil: " + error.message };
        return next;
      });
    } finally {
      if (activeChatRequest.current === controller) activeChatRequest.current = null;
      setBusy(false);
    }
  }

  async function downloadModel(event) {    event.preventDefault();
    const name = modelName.trim();
    if (!name || pulling) return;
    setPulling(true); setProgress(0); setModelStatus("Starter nedlasting…");
    try {
      const response = await fetch(`${API}/api/models/pull`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name }) });
      if (!response.ok || !response.body) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail || "Kunne ikke starte nedlastingen");
      }
      const reader = response.body.getReader(); const decoder = new TextDecoder(); let buffer = "";
      while (true) {
        const { value, done } = await reader.read(); if (done) break;
        buffer += decoder.decode(value, { stream: true }); const lines = buffer.split("\n"); buffer = lines.pop() || "";
        for (const line of lines) {
          if (!line.trim()) continue;
          const item = JSON.parse(line);
          if (item.error) throw new Error(item.error);
          if (item.total && item.completed) setProgress(Math.round(item.completed / item.total * 100));
          setModelStatus(item.status || "Laster ned modell…");
        }
      }
      setProgress(100); setModelStatus("Modellen er klar!"); setModelName(""); await refreshModels();
    } catch (error) { setModelStatus(`Feil: ${error.message}`); }
    finally { setPulling(false); }
  }

  async function buildJarvisModel() {
    const baseModel = activeModel && !activeModel.startsWith("jarvis-assistant:")
      ? activeModel
      : models.find((item) => !item.name.startsWith("jarvis-assistant:"))?.name;
    if (!baseModel || pulling) {
      setModelStatus("Last ned eller velg en grunnmodell først.");
      return;
    }
    setPulling(true); setProgress(0); setModelStatus("Bygger din lokale JARVIS-modell fra " + baseModel + "…");
    try {
      const response = await fetch(API + "/api/models/jarvis/create", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ base_model: baseModel })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Kunne ikke bygge JARVIS-modellen.");
      setProgress(100);
      setModelStatus("JARVIS AI er bygget og valgt. Grunnmodell: " + data.base_model);
      await refreshModels();
    } catch (error) {
      setModelStatus("Feil: " + error.message);
    } finally {
      setPulling(false);
    }
  }

  async function removeModel(name) {
    if (!window.confirm(`Vil du slette modellen ${name} fra PC-en?`)) return;
    try {
      const response = await fetch(`${API}/api/models/${encodeURIComponent(name)}`, { method: "DELETE" });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Kunne ikke slette modellen");
      setModelStatus(`Slettet ${name}`); await refreshModels();
    } catch (error) { setModelStatus(`Feil: ${error.message}`); }
  }

  return (
    <main className="shell">
      <aside className="sidebar">
        <div className="brand"><span className="brand-mark">J</span><div><strong>JARVIS</strong><small>PERSONAL AI</small></div></div>
        <div className="nav-label">ARBEIDSOMRÅDE</div>
        <button className={"nav-item" + (![showSystem,showVoice,showModels,showMemory,showTasks,showSkills,showFiles].some(Boolean) ? " active" : "")} onClick={() => { setShowSystem(false); setShowVoice(false); setShowModels(false); setShowMemory(false); setShowTasks(false); setShowSkills(false); setShowFiles(false); loadDashboard(); }}>⌂ <span>Oversikt</span></button>
        <button className={"nav-item" + (showSystem ? " active" : "")} onClick={() => { const next = !showSystem; setShowSystem(next); setShowModels(false); setShowMemory(false); setShowVoice(false); setShowTasks(false); setShowSkills(false); setShowFiles(false); if (next) loadSystemStatus(); }}>▥ <span>PC-status</span></button>
        <button className={"nav-item" + (showVoice ? " active" : "")} onClick={() => { const next = !showVoice; setShowVoice(next); setShowSystem(false); setShowModels(false); setShowMemory(false); setShowTasks(false); setShowSkills(false); setShowFiles(false); if (next) { loadVoices(); loadVoiceStudio(); } }}>♫ <span>Stemme</span></button>
        <button className="nav-item" onClick={() => { setShowModels(!showModels); setShowMemory(false); setShowTasks(false); setShowVoice(false); setShowSkills(false); setShowFiles(false); setShowVoice(false); setShowSystem(false); }}>◈ <span>AI-modeller</span></button>
        <button className="nav-item" onClick={() => { setShowMemory(!showMemory); setShowModels(false); setShowTasks(false); setShowSkills(false); setShowVoice(false); setShowFiles(false); setShowSystem(false); setShowVoice(false); loadMemory(); }}>✧ <span>Hukommelse</span></button>
        <button className="nav-item" onClick={() => { setShowTasks(!showTasks); setShowModels(false); setShowMemory(false); setShowVoice(false); setShowSkills(false); setShowFiles(false); setShowVoice(false); setShowSystem(false); loadTasks(); loadApprovedApps(); loadApprovedFolders(); }}>✓ <span>Oppgaver</span></button>
        <button className="nav-item" onClick={() => { setShowSkills(!showSkills); setShowModels(false); setShowMemory(false); setShowVoice(false); setShowTasks(false); setShowFiles(false); setShowSystem(false); setShowVoice(false); loadSkills(); }}>⌘ <span>Ferdigheter</span></button>
        <button className="nav-item" onClick={() => { setShowFiles(!showFiles); setShowModels(false); setShowMemory(false); setShowVoice(false); setShowTasks(false); setShowSkills(false); setShowVoice(false); setShowSystem(false); setSelectedFile(null); loadFiles(); }}>▤ <span>Filer</span></button>
        <button className="nav-item" disabled>⚙ <span>Automatisering · kommer</span></button>
        <div className="sidebar-bottom"><span className="status-dot" /> Lokal AI · Privat på PC-en</div>
      </aside>
      <section className="main-panel">
        <header className="topbar"><div><span className="eyebrow">PERSONLIG ASSISTENT</span><h1>Kontrollsenter</h1></div><div className="connection"><span className="status-dot" />{status}</div></header>
        <section className="command-center">
          <div className="command-heading"><div><span className="eyebrow">JARVIS COMMAND CENTER</span><h2>God dag. Hva skal vi få gjort?</h2><p>En samlet oversikt over AI, PC-en og aktivitetene dine.</p></div><button className="secondary-button" onClick={() => { refreshModels(); loadDashboard(); }}>Oppdater oversikt</button></div>
          <div className="command-grid">
            <article className="command-tile"><span>AI-MODELL</span><strong>{activeModel}</strong><small>{dashboardHealth?.ollama === "connected" ? "Ollama tilkoblet" : "Ollama ikke tilkoblet"}</small></article>
            <article className="command-tile"><span>MODELLER I MINNET</span><strong>{runningModels.length}</strong><small>{runningModels.map((model) => model.name).join(", ") || "Ingen aktive modeller rapportert"}</small></article>
            <article className="command-tile"><span>VENTER PÅ GODKJENNING</span><strong>{dashboardTasks.filter((task) => task.status === "awaiting_approval").length}</strong><small>{dashboardTasks.length} nylige oppgaver</small></article>
            <article className="command-tile"><span>UTVIDELSER</span><strong>{extensionCatalog.filter((item) => item.status === "implemented").length} / {extensionCatalog.length}</strong><small>{dashboardSkills.filter((skill) => skill.enabled).length} ferdigheter aktivert</small></article>
          </div>
          {dashboardSystem && <div className="command-system"><span>PC</span><strong>CPU {dashboardSystem.cpu_percent}%</strong><strong>RAM {dashboardSystem.memory.percent}%</strong><strong>Disk {dashboardSystem.disk.percent}%</strong><strong>{dashboardSystem.gpu ? "GPU " + dashboardSystem.gpu.utilization_percent + "%" : "GPU ikke tilgjengelig"}</strong></div>}
          {dashboardStatus && <p className="model-status">{dashboardStatus}</p>}
          <div className="command-quick-actions">
            <button className="secondary-button" onClick={clearChat}>Ny samtale</button>
            <button className="secondary-button" onClick={() => { setShowVoice(true); setShowSystem(false); setShowModels(false); setShowMemory(false); setShowTasks(false); setShowSkills(false); setShowFiles(false); loadVoices(); loadVoiceStudio(); }}>Stemme</button>
            <button className="secondary-button" onClick={() => { setShowSystem(true); setShowVoice(false); setShowModels(false); setShowMemory(false); setShowTasks(false); setShowSkills(false); setShowFiles(false); loadSystemStatus(); }}>PC-status</button>
            <button className="secondary-button" onClick={() => { setShowTasks(true); setShowVoice(false); setShowSystem(false); setShowModels(false); setShowMemory(false); setShowSkills(false); setShowFiles(false); loadTasks(); loadApprovedApps(); loadApprovedFolders(); }}>Oppgaver</button>
            <button className="secondary-button" onClick={() => { setShowSkills(true); setShowVoice(false); setShowSystem(false); setShowModels(false); setShowMemory(false); setShowTasks(false); setShowFiles(false); loadSkills(); }}>Utvidelser</button>
          </div>
        </section>
        <AIProviderPanel provider={aiProvider} onProviderChange={setAiProvider} model={aiModel} onModelChange={setAiModel} />
        <PcControlPanel />
        <AgentAutomationPanel />
        {showVoice && <section className="models-card">
          <div className="section-heading"><div><span className="eyebrow">VOICE ENGINE · LOKALT</span><h2>JARVIS-stemme</h2></div><button className="secondary-button" onClick={() => { loadVoices(); loadVoiceInputStatus(); }}>Oppdater</button></div>
          <div className="voice-input-card">
            <div><strong>Mikrofon · Norsk og engelsk</strong><small>{voiceInputInfo?.model_downloaded ? "Lokal modell installert" : "Lokal modell lastes ned ved første bruk"}</small></div>
            <p className="muted">Trykk for å snakke. Lyd sendes bare til JARVIS på denne PC-en, transkriberes lokalt og slettes etterpå.</p>
            <button className={isRecording ? "delete-button" : "selected-button"} onClick={isRecording ? stopVoiceCapture : startVoiceCapture} disabled={isTranscribing}>{isRecording ? "Stopp opptak" : isTranscribing ? "Transkriberer…" : "Start mikrofon"}</button>
            <p className="model-status">{voiceInputStatus}</p>
          </div>
          <div className="voice-input-card">
            <div><strong>VoiceStudio · Stemme-kloning</strong><small>{voiceStudioStatus?.available ? "Lokal API tilkoblet · 127.0.0.1:3900" : "Venter på VoiceStudio · 127.0.0.1:3900"}</small></div>
            <p className="muted">Lagre først en stemmeprofil i VoiceStudio. Lim deretter inn profil-ID-en her for å bruke stemmen når JARVIS leser opp svar. Bruk bare din egen stemme eller en stemme du har tydelig tillatelse til å bruke.</p>
            <div className="model-form"><input value={voiceStudioProfile} onChange={(e) => setVoiceStudioProfile(e.target.value)} placeholder="VoiceStudio-profil-ID" aria-label="VoiceStudio-profil-ID" /></div>
            <label className="voice-provider-toggle"><input type="checkbox" checked={voiceStudioEnabled} onChange={(e) => setVoiceStudioEnabled(e.target.checked)} /> Bruk VoiceStudio som JARVIS-stemme</label>
            <div className="model-actions"><button className="secondary-button" onClick={loadVoiceStudio}>Sjekk tilkobling</button><button className="selected-button" onClick={saveVoiceStudioSettings}>Lagre stemmevalg</button></div>
            {voiceStudioMessage && <p className="model-status">{voiceStudioMessage}</p>}
            <small>VoiceStudio må installeres og startes separat. JARVIS inkluderer ikke programmet eller stemmemodellene.</small>
          </div>
          <p className="muted">Velg en stemme som allerede er installert i Windows. Opplesing skjer lokalt.</p>
          {voiceStatusMessage && <p className="model-status">{voiceStatusMessage}</p>}
          <div className="model-list">{voices.map((voice) => <div className="model-row" key={voice.id}><div><strong>{voice.name}</strong><small>{voice.language || "Windows SAPI-stemme"}</small></div><button className={selectedVoice === voice.id ? "selected-button" : "secondary-button"} onClick={() => chooseVoice(voice.id)}>{selectedVoice === voice.id ? "Valgt" : "Velg stemme"}</button></div>)}{voices.length === 0 && <p className="muted">Ingen lokale stemmer tilgjengelig.</p>}</div>
        </section>}
        {showSystem && <section className="models-card">
          <div className="section-heading"><div><span className="eyebrow">SYSTEM · LOKALT</span><h2>PC-oversikt</h2></div><button className="secondary-button" onClick={loadSystemStatus}>Oppdater</button></div>
          {systemStatus && <p className="model-status">{systemStatus}</p>}
          {systemInfo && <><p className="muted">{systemInfo.platform} · {systemInfo.processor} · {systemInfo.logical_cpus} logiske kjerner</p>
            <div className="system-grid">
              <div className="system-metric"><span>CPU-BRUK</span><strong>{systemInfo.cpu_percent}%</strong><small>{systemInfo.logical_cpus} kjerner</small></div>
              <div className="system-metric"><span>RAM-BRUK</span><strong>{systemInfo.memory.percent}%</strong><small>{systemInfo.memory.used_gb} / {systemInfo.memory.total_gb} GB</small></div>
              <div className="system-metric"><span>DISK-BRUK</span><strong>{systemInfo.disk.percent}%</strong><small>{systemInfo.disk.free_gb} GB ledig av {systemInfo.disk.total_gb} GB</small></div>
              <div className="system-metric"><span>GPU</span><strong>{systemInfo.gpu ? systemInfo.gpu.name : "Ikke funnet"}</strong><small>{systemInfo.gpu ? systemInfo.gpu.memory_used_mb + " / " + systemInfo.gpu.memory_total_mb + " MB · " + systemInfo.gpu.utilization_percent + "% bruk" : "NVIDIA nvidia-smi er ikke tilgjengelig"}</small></div>
            </div></>}
        </section>}
        {showFiles && <section className="models-card">
          <div className="section-heading"><div><span className="eyebrow">SANDBOX · LOKAL TEKSTLAGRING</span><h2>JARVIS-filer</h2></div><button className="secondary-button" onClick={loadFiles}>Oppdater</button></div>
          <p className="muted">JARVIS kan bare vise og åpne tekstfiler i sitt eget arbeidsområde. Nye filer krever godkjenning før de opprettes.</p>
          <p className="model-status">Lagringssted: %LOCALAPPDATA%\\JARVIS\\workspace</p>
          <form className="model-form" onSubmit={searchFiles}><input value={fileSearchQuery} onChange={(e) => setFileSearchQuery(e.target.value)} placeholder="Søk i JARVIS sine tekstfiler…" aria-label="Søk i tekstfiler" /><button type="submit" disabled={!fileSearchQuery.trim()}>Søk</button></form>
          {fileSearchResults.length > 0 && <div className="model-list">{fileSearchResults.map((match, index) => <div className="model-row" key={match.name + "-" + match.line + "-" + index}><div><strong>{match.name} · linje {match.line}</strong><small>{match.snippet}</small></div><button className="secondary-button" onClick={() => openFile(match.name)}>Åpne</button></div>)}</div>}
          <form className="model-form file-form" onSubmit={requestFile}>
            <input value={fileName} onChange={(e) => setFileName(e.target.value)} placeholder="Filnavn, f.eks. prosjekt.txt" aria-label="Filnavn" />
            <textarea value={fileDraft} onChange={(e) => setFileDraft(e.target.value)} placeholder="Skriv innholdet i tekstfilen…" aria-label="Filinnhold" rows={5} />
            <button type="submit" disabled={!fileName.trim() || !fileDraft.trim()}>Be om å opprette fil</button>
          </form>
          {fileStatus && <p className="model-status">{fileStatus}</p>}
          <div className="model-list">{files.map((file) => <div className="model-row" key={file.name}><div><strong>{file.name}</strong><small>{file.size} byte</small></div><button className="secondary-button" onClick={() => openFile(file.name)}>Åpne</button></div>)}{files.length === 0 && <p className="muted">Ingen tekstfiler i arbeidsområdet ennå.</p>}</div>
          {selectedFile && <div className="file-preview"><div className="section-heading"><strong>{selectedFile.name}</strong><button className="secondary-button" onClick={() => setSelectedFile(null)}>Lukk</button></div><pre>{selectedFile.content}</pre></div>}
          <button className="secondary-button" onClick={() => { setShowFiles(false); setShowTasks(true); loadTasks(); }}>Se oppgaver for godkjenning</button>
        </section>}
        {showSkills && <section className="models-card">
          <div className="section-heading"><div><span className="eyebrow">SKILL ENGINE · MODULER</span><h2>JARVIS-ferdigheter</h2></div><button className="secondary-button" onClick={loadSkills}>Oppdater</button></div>
          <p className="muted">Ferdigheter er separate, registrerte moduler. Du kan slå dem av og på. Deaktiverte ferdigheter kan ikke utføre nye oppgaver, heller ikke oppgaver som allerede venter på godkjenning.</p>
          {skillStatus && <p className="model-status">{skillStatus}</p>}
          <div className="model-list">{skills.map((skill) => <div className="model-row" key={skill.id}><div><strong>{skill.name} {skill.enabled ? "· Aktiv" : "· Deaktivert"}</strong><small>{skill.description}<br />Tillatelser: {skill.permissions.join(", ")}</small></div><button className={skill.enabled ? "delete-button" : "selected-button"} onClick={() => toggleSkill(skill)}>{skill.enabled ? "Deaktiver" : "Aktiver"}</button></div>)}{skills.length === 0 && <p className="muted">Ingen ferdigheter registrert.</p>}</div>
          <div className="audit-panel">
            <div className="section-heading"><strong>Utvidelseskatalog</strong><span className="muted">{extensionCatalog.filter((item) => item.status === "implemented").length} implementert av {extensionCatalog.length}</span></div>
            <div className="extension-controls">
              <input value={extensionQuery} onChange={(event) => setExtensionQuery(event.target.value)} placeholder="Søk etter utvidelse…" aria-label="Søk etter utvidelse" />
              <select value={extensionStatusFilter} onChange={(event) => setExtensionStatusFilter(event.target.value)} aria-label="Filtrer utvidelser">
                <option value="all">Alle statuser</option><option value="implemented">Implementert</option><option value="planned">Planlagt</option>
              </select>
            </div>
            <div className="model-list">{extensionCatalog.filter((extension) => (extensionStatusFilter === "all" || extension.status === extensionStatusFilter) && (extension.name + " " + extension.description + " " + extension.category).toLowerCase().includes(extensionQuery.trim().toLowerCase())).map((extension) => <div className="model-row" key={extension.id}><div><strong>{extension.name} · {extension.status === "implemented" ? "Implementert" : "Planlagt"}</strong><small>{extension.description}</small></div><span className="muted">{extension.requires_approval ? "Godkjenning kreves" : ""}</span></div>)}{extensionCatalog.filter((extension) => (extensionStatusFilter === "all" || extension.status === extensionStatusFilter) && (extension.name + " " + extension.description + " " + extension.category).toLowerCase().includes(extensionQuery.trim().toLowerCase())).length === 0 && <p className="muted">Ingen utvidelser matcher søket.</p>}</div>
          </div>
          <div className="audit-panel"><div className="section-heading"><strong>Aktivitetslogg</strong><button className="secondary-button" onClick={loadAudit}>Oppdater logg</button></div><div className="model-list">{auditEvents.map((event) => <div className="model-row" key={event.id}><div><strong>{event.event_type}</strong><small>{event.target}{event.details ? " · " + event.details : ""} · {new Date(event.created_at + "Z").toLocaleString("no-NO")}</small></div></div>)}{auditEvents.length === 0 && <p className="muted">Ingen aktivitet registrert ennå.</p>}</div></div>
          <p className="privacy-note">Bare innebygde og gjennomgåtte ferdigheter vises her. Eksterne moduler kan ikke installeres eller kjøre vilkårlig kode ennå.</p>
        </section>}
        {showTasks && <section className="models-card">
          <div className="section-heading"><div><span className="eyebrow">TASK ENGINE · GODKJENNING</span><h2>JARVIS-oppgaver</h2></div><button className="secondary-button" onClick={loadTasks}>Oppdater</button></div>
          <p className="muted">Alle handlinger venter på godkjenning. Appstarter åpner bare programmer fra en fast, begrenset liste.</p>
          <div className="section-heading"><div><span className="eyebrow">GODKJENTE WINDOWS-APPER</span><h2>Åpne et program</h2></div><button className="secondary-button" onClick={loadApprovedApps}>Oppdater</button></div>
          <div className="model-list">{approvedApps.map((app) => <div className="model-row" key={app.id}><div><strong>{app.name}</strong><small>{app.available ? "Tilgjengelig på denne PC-en" : "Ikke funnet på denne PC-en"}</small></div><button className="selected-button" disabled={!app.available} onClick={() => requestAppLaunch(app)}>Be om å åpne</button></div>)}{approvedApps.length === 0 && <p className="muted">Aktiver Appstarter under Ferdigheter og trykk Oppdater.</p>}</div>
          <div className="section-heading"><div><span className="eyebrow">GODKJENTE MAPPER</span><h2>Åpne en mappe</h2></div><button className="secondary-button" onClick={loadApprovedFolders}>Oppdater</button></div>
          <div className="model-list">{approvedFolders.map((folder) => <div className="model-row" key={folder.id}><div><strong>{folder.name}</strong><small>{folder.available ? "Tilgjengelig på denne PC-en" : "Mappen finnes ikke"}</small></div><button className="selected-button" disabled={!folder.available} onClick={() => requestFolderOpen(folder)}>Be om å åpne</button></div>)}{approvedFolders.length === 0 && <p className="muted">Aktiver Appstarter og trykk Oppdater.</p>}</div>
          <form className="model-form" onSubmit={createTask}><input value={taskDraft} onChange={(e) => setTaskDraft(e.target.value)} placeholder="Hva skal JARVIS lagre i hukommelsen?" aria-label="Oppgaveinnhold" /><button type="submit" disabled={!taskDraft.trim()}>Opprett oppgave</button></form>
          {taskStatus && <p className="model-status">{taskStatus}</p>}
          <div className="model-list">{tasks.map((task) => <div className="model-row" key={task.id}><div><strong>{task.title}</strong><small>{taskSummary(task)} · {task.status === "awaiting_approval" ? "Venter på godkjenning" : task.status === "completed" ? "Fullført" : task.status === "failed" ? "Feilet" : "Avbrutt"}</small></div>{task.status === "awaiting_approval" && <div className="model-actions"><button className="selected-button" onClick={() => updateTask(task.id, "approve")}>Godkjenn</button><button className="delete-button" onClick={() => updateTask(task.id, "cancel")}>Avbryt</button></div>}</div>)}{tasks.length === 0 && <p className="muted">Ingen oppgaver ennå.</p>}</div>
        </section>}
        {showMemory && <section className="models-card">
          <div className="section-heading"><div><span className="eyebrow">LOKAL SQLITE-DATABASE</span><h2>JARVIS-hukommelse</h2></div><button className="secondary-button" onClick={loadMemory}>Oppdater</button></div>
          <p className="muted">Lagre informasjon JARVIS skal kunne bruke senere. Du bestemmer selv hva som lagres og kan slette notater.</p>
          <form className="model-form" onSubmit={searchMemory}><input value={memorySearchQuery} onChange={(e) => setMemorySearchQuery(e.target.value)} placeholder="Søk i lagrede minner…" aria-label="Søk i hukommelsen" /><button type="submit">Søk</button><button type="button" className="secondary-button" onClick={() => { setMemorySearchQuery(""); loadMemory(); }}>Vis alle</button></form>
          <form className="model-form" onSubmit={saveMemory}><input value={memoryDraft} onChange={(e) => setMemoryDraft(e.target.value)} placeholder="Skriv et notat JARVIS skal huske…" aria-label="Nytt minnenotat" /><button type="submit" disabled={!memoryDraft.trim()}>Lagre</button></form>
          {memoryStatus && <p className="model-status">{memoryStatus}</p>}
          <div className="model-list">{memoryNotes.map((note) => <div className="model-row" key={note.id}><div><strong>{note.pinned ? "★ " : ""}{note.content}</strong><small>{new Date(note.created_at + "Z").toLocaleString("no-NO")}{note.tags?.length ? " · " + note.tags.join(", ") : ""}</small></div><div className="model-actions"><button className="secondary-button" onClick={() => updateMemoryMetadata(note)}>{note.pinned ? "Løsne / etiketter" : "Fest / etiketter"}</button><button className="delete-button" onClick={() => removeMemory(note.id)}>Slett</button></div></div>)}{memoryNotes.length === 0 && <p className="muted">Ingen notater lagret ennå.</p>}</div>
        </section>}
        {showModels && <section className="models-card">
          <div className="section-heading"><div><span className="eyebrow">OLLAMA</span><h2>AI-modeller</h2></div><button className="secondary-button" onClick={refreshModels}>Oppdater</button></div>
          <p className="muted">Last ned modeller direkte til Ollama på denne PC-en. Store modeller kan bruke mye lagringsplass og minne.</p>
          <div className="jarvis-model-builder">
            <div><span className="eyebrow">DIN EGEN MODELL</span><h3>JARVIS AI</h3><p>Bygg en egen lokal JARVIS-modell basert på en installert Ollama-modell. Den får JARVIS sin rolle, oppgaveforståelse og sikkerhetsregler, og kobles til PC-verktøyene gjennom JARVIS sitt godkjenningssystem.</p><small>Dette er en tilpasset modellprofil, ikke en grunnmodell trent fra bunnen av. Grunnmodellens vekter gjenbrukes lokalt.</small></div>
            <button className="selected-button" onClick={buildJarvisModel} disabled={pulling || (!models.some((item) => !item.name.startsWith("jarvis-assistant:")))}>{pulling ? "Bygger…" : models.some((item) => item.name.startsWith("jarvis-assistant:")) ? "Bygg JARVIS AI på nytt" : "Bygg JARVIS AI"}</button>
          </div>
          <p className="muted">Kjører nå: {runningModels.length ? runningModels.map((model) => model.name).join(", ") : "Ingen modell rapportert som aktiv i Ollama."}</p>
          <form className="model-form" onSubmit={downloadModel}><input value={modelName} onChange={(e) => setModelName(e.target.value)} placeholder="Modellnavn, f.eks. llama3.2:3b" aria-label="Modellnavn" /><button type="submit" disabled={pulling || !modelName.trim()}>{pulling ? "Laster ned…" : "Last ned"}</button></form>
          {pulling && <div className="progress-track"><div className="progress-fill" style={{ width: `${progress}%` }} /></div>}
          {modelStatus && <p className="model-status">{modelStatus}{pulling ? ` · ${progress}%` : ""}</p>}
          <div className="model-list">{models.map((model) => <div className="model-row" key={model.digest || model.name}><div><strong>{model.name}</strong><small>{model.details?.parameter_size || "Modell"} · {model.size ? `${(model.size / 1e9).toFixed(1)} GB` : ""}</small></div><div className="model-actions"><button className={activeModel === model.name ? "selected-button" : "secondary-button"} onClick={() => chooseModel(model.name)}>{activeModel === model.name ? "Aktiv" : "Bruk modell"}</button><button className="delete-button" onClick={() => removeModel(model.name)} disabled={activeModel === model.name}>Slett</button></div></div>)}{models.length === 0 && <p className="muted">Ingen modeller funnet. Sjekk at Ollama kjører.</p>}</div>
        </section>}
        <section className="welcome-card"><div><span className="eyebrow">JARVIS CORE · VERSJON 0.4</span><h2>Hva skal vi få gjort?</h2><p>Din lokale AI-assistent. Bygges ut med modeller, hukommelse og verktøy.</p></div><div className="orb"><span /></div></section>
        <section className="chat-card">
          <div className="section-heading"><div><span className="eyebrow">SAMTALE</span><h2>Snakk med JARVIS</h2></div><div className="chat-actions"><button className="secondary-button" onClick={exportChat}>Eksporter</button><button className="secondary-button" onClick={clearChat}>Ny samtale</button><button className="model-tag model-button" onClick={() => { setShowModels(!showModels); setShowMemory(false); setShowTasks(false); setShowSkills(false); setShowVoice(false); }}>{activeModel}</button></div></div>
          <div className="messages" aria-live="polite">{messages.map((item, index) => <div className={`message ${item.role}`} key={index}><span className="message-label">{item.role === "user" ? "DEG" : "JARVIS"}</span><p>{item.content}</p>{item.role === "assistant" && <button className="secondary-button" type="button" onClick={async () => { try { if (voiceStudioEnabled) { await speakWithVoiceStudio(item.content); } else { const response = await fetch(API + "/api/voice/speak", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text: item.content.slice(0, 2500), voice_id: selectedVoice || undefined }) }); const data = await response.json(); if (!response.ok) throw new Error(data.detail || "Kunne ikke starte tale."); } } catch (error) { window.alert(error.message || "Kunne ikke koble til JARVIS tale."); } }}>Les opp</button>}</div>)}{busy && <div className="message assistant"><span className="message-label">JARVIS</span><p className="thinking">Tenker…</p></div>}</div>
          <form className="composer" onSubmit={sendMessage}><input ref={chatInputRef} value={message} onChange={(e) => setMessage(e.target.value)} placeholder="Skriv eller snakk til JARVIS…" aria-label="Melding til JARVIS" /><button type="button" className={isRecording ? "stop-button" : "secondary-button"} onClick={isRecording ? stopVoiceCapture : startVoiceCapture} disabled={busy || isTranscribing} aria-label={isRecording ? "Stopp mikrofon" : "Start mikrofon"}>{isRecording ? "Stopp mic" : isTranscribing ? "Lytter…" : "🎙"}</button><button type="submit" disabled={busy || !message.trim()}>{busy ? "…" : "Send"}</button>{busy && <button type="button" className="stop-button" onClick={stopGeneration}>Stopp</button>}</form>
          <p className="privacy-note">Samtalehistorikken lagres lokalt i nettleseren. JARVIS bruker Ollama lokalt. {responseTiming && "Første tekst: " + (responseTiming.firstTokenMs / 1000).toFixed(1) + " s · Totalt: " + (responseTiming.totalMs / 1000).toFixed(1) + " s"}</p>
        </section>
      </section>
    </main>
  );
}
