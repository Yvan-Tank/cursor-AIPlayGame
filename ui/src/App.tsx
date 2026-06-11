import { useCallback, useEffect, useMemo, useState } from "react";

type Game = { id: string; name: string; description: string };
type WindowInfo = { hwnd: number; title: string; pid: number; width: number; height: number };
type Status = {
  running: boolean;
  paused: boolean;
  game_id: string;
  scene: string;
  task: string;
  failures: number;
  actions_executed: number;
  last_error: string;
  dry_run?: boolean;
};
type LogEntry = { ts: number; level: string; category: string; message: string };

const engineUrl =
  (window as unknown as { aiPlayGame?: { engineUrl: string } }).aiPlayGame?.engineUrl ||
  "http://127.0.0.1:8765";

async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${engineUrl}${path}`, init);
  return res.json() as Promise<T>;
}

export default function App() {
  const [games, setGames] = useState<Game[]>([]);
  const [windows, setWindows] = useState<WindowInfo[]>([]);
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const [status, setStatus] = useState<Status | null>(null);
  const [preview, setPreview] = useState("");
  const [gameId, setGameId] = useState("demo_idle");
  const [hwnd, setHwnd] = useState<number | "">("");
  const [goal, setGoal] = useState("刷日常");
  const [dryRun, setDryRun] = useState(false);
  const [wsConnected, setWsConnected] = useState(false);
  const [tickLog, setTickLog] = useState<string[]>([]);

  const refreshMeta = useCallback(async () => {
    const [g, w, s, l] = await Promise.all([
      api<Game[]>("/api/games"),
      api<WindowInfo[]>("/api/windows"),
      api<Status>("/api/status"),
      api<LogEntry[]>("/api/logs"),
    ]);
    setGames(g);
    setWindows(w);
    setStatus(s);
    setLogs(l);
    setDryRun(!!s.dry_run);
  }, []);

  useEffect(() => {
    refreshMeta();
    const ws = new WebSocket(engineUrl.replace("http", "ws") + "/ws");
    ws.onopen = () => setWsConnected(true);
    ws.onclose = () => setWsConnected(false);
    ws.onmessage = (ev) => {
      const data = JSON.parse(ev.data);
      if (data.status) setStatus(data.status);
      if (data.preview) setPreview(`data:image/jpeg;base64,${data.preview}`);
      if (data.type === "tick") {
        setTickLog((prev) =>
          [
            `[${data.scene}] conf=${(data.confidence * 100).toFixed(0)}% actions=${(data.actions || []).join(",")}`,
            ...prev,
          ].slice(0, 30)
        );
      }
    };
    const timer = setInterval(refreshMeta, 5000);
    return () => {
      ws.close();
      clearInterval(timer);
    };
  }, [refreshMeta]);

  const statusBadge = useMemo(() => {
    if (!status?.running) return "stopped";
    if (status.paused) return "paused";
    return "running";
  }, [status]);

  const start = async () => {
    await api("/api/start", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        game_id: gameId,
        hwnd: hwnd === "" ? null : Number(hwnd),
        goal,
      }),
    });
    await refreshMeta();
  };

  const toggleDryRun = async () => {
    const next = !dryRun;
    await api("/api/dry-run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ enabled: next }),
    });
    setDryRun(next);
  };

  return (
    <div className="app">
      <aside className="sidebar">
        <h1>AI Play Game</h1>
        <span className={`badge ${statusBadge}`}>
          {statusBadge === "running" ? "运行中" : statusBadge === "paused" ? "已暂停" : "已停止"}
        </span>
        <span className="badge">{wsConnected ? "WS 已连接" : "WS 断开"}</span>

        <label>
          游戏 Profile
          <select value={gameId} onChange={(e) => setGameId(e.target.value)}>
            {games.map((g) => (
              <option key={g.id} value={g.id}>
                {g.name}
              </option>
            ))}
          </select>
        </label>

        <label>
          目标窗口
          <select
            value={hwnd}
            onChange={(e) => setHwnd(e.target.value ? Number(e.target.value) : "")}
          >
            <option value="">自动匹配</option>
            {windows.map((w) => (
              <option key={w.hwnd} value={w.hwnd}>
                {w.title.slice(0, 40)} ({w.width}x{w.height})
              </option>
            ))}
          </select>
        </label>

        <label>
          任务目标
          <input value={goal} onChange={(e) => setGoal(e.target.value)} placeholder="刷日常" />
        </label>

        <div className="toolbar">
          <button onClick={start}>开始</button>
          <button className="secondary" onClick={() => api("/api/pause", { method: "POST" })}>
            暂停
          </button>
          <button className="secondary" onClick={() => api("/api/resume", { method: "POST" })}>
            恢复
          </button>
          <button className="danger" onClick={() => api("/api/stop", { method: "POST" })}>
            停止
          </button>
        </div>

        <div className="toolbar">
          <button className="secondary" onClick={toggleDryRun}>
            干跑模式: {dryRun ? "开" : "关"}
          </button>
          <button
            className="secondary"
            onClick={() => api("/api/export-recording", { method: "POST" })}
          >
            导出录制
          </button>
        </div>
      </aside>

      <main className="main">
        <section className="status-card">
          <h1>运行状态</h1>
          <div className="status-grid">
            <div>场景: {status?.scene || "-"}</div>
            <div>任务: {status?.task || "-"}</div>
            <div>失败计数: {status?.failures ?? 0}</div>
            <div>已执行动作: {status?.actions_executed ?? 0}</div>
            <div>游戏: {status?.game_id || "-"}</div>
            <div>错误: {status?.last_error || "-"}</div>
          </div>
        </section>

        <section className="panel preview">
          {preview ? <img src={preview} alt="game preview" /> : <span>等待截图预览...</span>}
        </section>

        <section className="panel">
          <h1>实时 Tick 日志</h1>
          <div className="logs">
            {tickLog.map((line, i) => (
              <div key={i} className="log-line">
                {line}
              </div>
            ))}
          </div>
        </section>

        <section className="panel">
          <h1>引擎日志</h1>
          <div className="logs">
            {logs.map((l, i) => (
              <div key={i} className="log-line">
                [{l.level}] {l.category}: {l.message}
              </div>
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}
