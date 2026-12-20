const { app, BrowserWindow, protocol } = require("electron");
const fs = require("node:fs/promises");
const { spawn } = require("node:child_process");
const http = require("node:http");
const path = require("node:path");

protocol.registerSchemesAsPrivileged([{ scheme: "jarvis", privileges: { standard: true, secure: true, supportFetchAPI: true, corsEnabled: true } }]);

const gotLock = app.requestSingleInstanceLock();
if (!gotLock) app.quit();

let backend = null;
let mainWindow = null;
let shuttingDown = false;

function waitForBackend(timeoutMs = 60000) {
  const started = Date.now();
  return new Promise((resolve, reject) => {
    const check = () => {
      const req = http.get("http://127.0.0.1:8000/api/health", (res) => {
        res.resume();
        if (res.statusCode === 200) return resolve();
        retry();
      });
      req.setTimeout(1500, () => req.destroy());
      req.on("error", retry);
    };
    const retry = () => {
      if (Date.now() - started > timeoutMs) return reject(new Error("JARVIS backend startet ikke. Kontroller at Ollama og JARVIS kan kjøre på PC-en."));
      setTimeout(check, 500);
    };
    check();
  });
}

function startBackend() {
  if (app.isPackaged) {
    const executable = path.join(process.resourcesPath, "backend", "jarvis-api.exe");
    backend = spawn(executable, [], { windowsHide: true, stdio: "ignore", env: { ...process.env, PYTHONUTF8: "1" } });
  } else {
    const root = path.resolve(__dirname, "..");
    const python = process.env.JARVIS_PYTHON || (process.platform === "win32" ? "py" : "python3");
    const args = process.platform === "win32"
      ? ["-3", "-m", "uvicorn", "backend.app.main:app", "--host", "127.0.0.1", "--port", "8000"]
      : ["-m", "uvicorn", "backend.app.main:app", "--host", "127.0.0.1", "--port", "8000"];
    backend = spawn(python, args, { cwd: root, windowsHide: true, stdio: "ignore", env: { ...process.env, PYTHONPATH: root } });
  }
  backend.on("exit", (code) => {
    if (!shuttingDown && mainWindow && !mainWindow.isDestroyed()) {
      mainWindow.webContents.send("jarvis:backend-exited", code);
    }
  });
}

async function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1440,
    height: 940,
    minWidth: 920,
    minHeight: 640,
    backgroundColor: "#090d16",
    title: "JARVIS",
    autoHideMenuBar: true,
    webPreferences: {
      preload: path.join(__dirname, "preload.cjs"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
  });
  mainWindow.webContents.setWindowOpenHandler(() => ({ action: "deny" }));
  if (app.isPackaged) {
    await mainWindow.loadURL("jarvis://app/index.html");
  } else {
    const devUrl = process.env.JARVIS_DEV_UI_URL || "http://127.0.0.1:5173";
    await mainWindow.loadURL(devUrl);
  }
  mainWindow.on("closed", () => { mainWindow = null; });
}

app.on("second-instance", () => {
  if (!mainWindow || mainWindow.isDestroyed()) return;
  if (mainWindow.isMinimized()) mainWindow.restore();
  mainWindow.focus();
});

app.whenReady().then(async () => {
  if (!gotLock) return;
  app.setAppUserModelId("com.jarvis.localassistant");
  if (app.isPackaged) {
    const uiRoot = path.join(process.resourcesPath, "ui");
    const contentTypes = { ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".woff2": "font/woff2" };
    protocol.handle("jarvis", async (request) => {
      const url = new URL(request.url);
      const relative = decodeURIComponent(url.pathname).replace(/^\\/+/, "") || "index.html";
      const target = path.resolve(uiRoot, relative);
      if (target !== uiRoot && !target.startsWith(uiRoot + path.sep)) return new Response("Not found", { status: 404 });
      try {
        const body = await fs.readFile(target);
        return new Response(body, { headers: { "Content-Type": contentTypes[path.extname(target).toLowerCase()] || "application/octet-stream", "X-Content-Type-Options": "nosniff" } });
      } catch { return new Response("Not found", { status: 404 }); }
    });
  }
  startBackend();
  try {
    await waitForBackend();
    await createWindow();
  } catch (error) {
    const { dialog } = require("electron");
    dialog.showErrorBox("JARVIS kunne ikke starte", error.message);
    app.quit();
  }
});

app.on("before-quit", () => {
  shuttingDown = true;
  if (backend && !backend.killed) backend.kill();
});
app.on("window-all-closed", () => { if (process.platform !== "darwin") app.quit(); });
app.on("activate", () => { if (BrowserWindow.getAllWindows().length === 0) createWindow(); });
