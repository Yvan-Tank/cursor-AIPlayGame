const { contextBridge } = require("electron");

contextBridge.exposeInMainWorld("aiPlayGame", {
  engineUrl: process.env.AI_PLAYGAME_ENGINE || "http://127.0.0.1:8765",
});
