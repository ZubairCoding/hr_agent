import { useCallback, useEffect, useState } from "react";

import { api } from "../lib/api";

type DocRow = {
  id: number;
  filename: string;
  doc_type: string;
  mime_type: string;
  created_at: string | null;
};

export function DocumentsPage() {
  const [rows, setRows] = useState<DocRow[]>([]);
  const [docType, setDocType] = useState("hr_policy");
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  const load = useCallback(async () => {
    const res = await api.get<DocRow[]>("/documents");
    setRows(res.data);
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function upload(e: React.FormEvent) {
    e.preventDefault();
    if (!file || busy) return;
    setBusy(true);
    setMsg(null);
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("doc_type", docType.trim() || "general");
      await api.post("/documents/upload", fd, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setFile(null);
      setMsg("Uploaded and indexed.");
      await load();
    } catch (err: unknown) {
      const ax = err as { response?: { data?: { detail?: string } } };
      setMsg(ax.response?.data?.detail || "Upload failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-lg font-semibold text-slate-900">Knowledge base</h2>
        <p className="text-sm text-slate-600 mt-1">
          Upload PDF or TXT for RAG. Use <code className="px-1 bg-slate-100 rounded">doc_type</code> for
          metadata filters (e.g. <code className="px-1 bg-slate-100 rounded">hr_policy</code>,{" "}
          <code className="px-1 bg-slate-100 rounded">handbook</code>).
        </p>
      </div>

      <form onSubmit={upload} className="bg-white border rounded-xl p-4 space-y-3 max-w-xl">
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">Document type</label>
          <input
            className="w-full rounded-md border px-3 py-2 text-sm"
            value={docType}
            onChange={(e) => setDocType(e.target.value)}
            placeholder="hr_policy"
          />
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">File (.pdf, .txt)</label>
          <input
            type="file"
            accept=".pdf,.txt,application/pdf,text/plain"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            className="text-sm"
          />
        </div>
        {msg && <p className="text-sm text-slate-700">{msg}</p>}
        <button
          type="submit"
          disabled={busy || !file}
          className="rounded-md bg-slate-900 text-white px-4 py-2 text-sm font-medium disabled:opacity-60"
        >
          {busy ? "Uploading…" : "Upload & embed"}
        </button>
      </form>

      <div>
        <h3 className="text-sm font-medium text-slate-800 mb-2">Recent documents</h3>
        <div className="border rounded-xl overflow-hidden bg-white">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-left text-slate-600">
              <tr>
                <th className="px-3 py-2">ID</th>
                <th className="px-3 py-2">File</th>
                <th className="px-3 py-2">Type</th>
                <th className="px-3 py-2">MIME</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id} className="border-t">
                  <td className="px-3 py-2">{r.id}</td>
                  <td className="px-3 py-2">{r.filename}</td>
                  <td className="px-3 py-2">{r.doc_type}</td>
                  <td className="px-3 py-2 text-slate-600">{r.mime_type}</td>
                </tr>
              ))}
              {rows.length === 0 && (
                <tr>
                  <td colSpan={4} className="px-3 py-6 text-center text-slate-500">
                    No documents yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
