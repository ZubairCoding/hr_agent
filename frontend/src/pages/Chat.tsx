import { useState } from "react";

import { api } from "../lib/api";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000/api/v1";

type Source = {
  chunk_id: number;
  document_id: number;
  chunk_index: number;
  content: string;
  filename: string;
  doc_type: string;
  score: number;
};

type Msg = { role: "user" | "assistant"; text: string; sources?: Source[] };

export function ChatPage() {
  const [mode, setMode] = useState<"hr" | "orchestrate">("hr");
  const [useStream, setUseStream] = useState(false);
  const [items, setItems] = useState<Msg[]>([
    { role: "assistant", text: "HR Chat uses RAG over uploaded documents. Orchestrator runs multi-agent flows." },
  ]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [chatSessionId, setChatSessionId] = useState<string | null>(null);
  const [orchSessionId, setOrchSessionId] = useState<string | null>(null);

  async function sendStream(message: string) {
    const token = localStorage.getItem("access_token");
    const res = await fetch(`${API_URL}/agent/chat/stream`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify({ message, session_id: chatSessionId }),
    });
    if (!res.ok) {
      throw new Error(`Stream failed: ${res.status}`);
    }
    const reader = res.body?.getReader();
    if (!reader) throw new Error("No response body");
    const dec = new TextDecoder();
    let buffer = "";
    let acc = "";
    let sources: Source[] | undefined;
    let sid = chatSessionId;
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += dec.decode(value, { stream: true });
      const parts = buffer.split("\n\n");
      buffer = parts.pop() || "";
      for (const block of parts) {
        const line = block.trim();
        if (!line.startsWith("data: ")) continue;
        const payload = JSON.parse(line.slice(6)) as {
          type: string;
          text?: string;
          session_id?: string;
          sources?: Source[];
          detail?: string;
        };
        if (payload.type === "token" && payload.text) acc += payload.text;
        if (payload.type === "done") {
          if (payload.session_id) sid = payload.session_id;
          sources = payload.sources;
        }
        if (payload.type === "error") throw new Error(payload.detail || "stream error");
      }
    }
    if (sid) setChatSessionId(sid);
    setItems((prev) => [...prev, { role: "assistant", text: acc || "(empty)", sources }]);
  }

  async function send(e: React.FormEvent) {
    e.preventDefault();
    const message = text.trim();
    if (!message || busy) return;

    setItems((prev) => [...prev, { role: "user", text: message }]);
    setText("");
    setBusy(true);
    try {
      if (mode === "hr") {
        if (useStream) {
          await sendStream(message);
        } else {
          const res = await api.post("/agent/chat", {
            message,
            session_id: chatSessionId,
          });
          if (res.data.session_id) setChatSessionId(res.data.session_id);
          setItems((prev) => [
            ...prev,
            {
              role: "assistant",
              text: res.data.reply,
              sources: res.data.sources as Source[] | undefined,
            },
          ]);
        }
      } else {
        const res = await api.post("/agent/orchestrate", {
          message,
          session_id: orchSessionId,
        });
        if (res.data.session_id) setOrchSessionId(res.data.session_id);
        const summary = res.data.summary_text || JSON.stringify(res.data.steps, null, 2);
        setItems((prev) => [...prev, { role: "assistant", text: summary }]);
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Request failed";
      setItems((prev) => [...prev, { role: "assistant", text: `Error: ${msg}` }]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-lg font-semibold text-slate-900">AI Chat</h2>
        <p className="text-sm text-slate-600 mt-1">
          <code className="px-1 py-0.5 rounded bg-slate-100">/agent/chat</code> ·{" "}
          <code className="px-1 py-0.5 rounded bg-slate-100">/agent/chat/stream</code> ·{" "}
          <code className="px-1 py-0.5 rounded bg-slate-100">/agent/orchestrate</code>
        </p>
        <div className="mt-3 flex flex-wrap gap-2 items-center">
          <button
            type="button"
            onClick={() => setMode("hr")}
            className={`text-sm px-3 py-1.5 rounded-md ${
              mode === "hr" ? "bg-slate-900 text-white" : "bg-slate-100 text-slate-800"
            }`}
          >
            HR Chat (RAG)
          </button>
          <button
            type="button"
            onClick={() => setMode("orchestrate")}
            className={`text-sm px-3 py-1.5 rounded-md ${
              mode === "orchestrate" ? "bg-slate-900 text-white" : "bg-slate-100 text-slate-800"
            }`}
          >
            Orchestrator
          </button>
          {mode === "hr" && (
            <label className="flex items-center gap-2 text-sm text-slate-700 ml-2">
              <input
                type="checkbox"
                checked={useStream}
                onChange={(e) => setUseStream(e.target.checked)}
              />
              Stream tokens
            </label>
          )}
        </div>
      </div>

      <div className="bg-white border rounded-xl overflow-hidden">
        <div className="p-4 space-y-3 max-h-[60vh] overflow-auto">
          {items.map((m, idx) => (
            <div
              key={idx}
              className={`text-sm leading-relaxed ${
                m.role === "user" ? "text-slate-900" : "text-slate-700"
              }`}
            >
              <div className="text-xs font-medium text-slate-500 mb-1">
                {m.role === "user" ? "You" : "Assistant"}
              </div>
              <div className="whitespace-pre-wrap">{m.text}</div>
              {m.sources && m.sources.length > 0 && (
                <div className="mt-2 border-t pt-2 space-y-2">
                  <div className="text-xs font-medium text-slate-600">Sources</div>
                  <ul className="space-y-2">
                    {m.sources.map((s) => (
                      <li
                        key={s.chunk_id}
                        className="text-xs bg-slate-50 rounded-md p-2 border border-slate-100"
                      >
                        <div className="font-medium text-slate-800">
                          {s.filename} · chunk {s.chunk_index} · {s.doc_type} · score {s.score}
                        </div>
                        <div className="text-slate-600 mt-1 line-clamp-4">{s.content}</div>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          ))}
        </div>
        <form onSubmit={send} className="border-t p-3 flex gap-2">
          <input
            className="flex-1 rounded-md border px-3 py-2"
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder={
              mode === "hr"
                ? "Ask using internal docs (upload on Documents page)…"
                : "e.g. Screen this CV and match to job 1…"
            }
          />
          <button
            type="submit"
            disabled={busy || !text.trim()}
            className="rounded-md bg-slate-900 text-white px-4 py-2 text-sm font-medium disabled:opacity-60"
          >
            Send
          </button>
        </form>
      </div>
    </div>
  );
}
