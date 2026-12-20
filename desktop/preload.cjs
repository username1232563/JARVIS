const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("jarvisDesktop", Object.freeze({
  isDesktop: true,
  platform: process.platform,
  onBackendExited(callback) {
    if (typeof callback !== "function") return () => {};
    const listener = (_event, code) => callback(code);
    ipcRenderer.on("jarvis:backend-exited", listener);
    return () => ipcRenderer.removeListener("jarvis:backend-exited", listener);
  },
}));
