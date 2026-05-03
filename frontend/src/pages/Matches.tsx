import { useEffect, useState } from "react";

import { api } from "../lib/api";

type MatchRow = {
  id: number;
  candidate_id: number;
  job_id: number;
  match_score_1_to_100: number;
  rationale: string | null;
  created_at: string;
  candidate_name: string;
  job_title: string;
};

export function MatchesPage() {
  const [rows, setRows] = useState<MatchRow[]>([]);

  async function load() {
    const res = await api.get("/matches");
    setRows(res.data);
  }

  useEffect(() => {
    load();
  }, []);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">Matches</h2>
          <p className="text-sm text-slate-600 mt-1">AI matching history (score 1–100).</p>
        </div>
        <button
          type="button"
          onClick={load}
          className="text-sm px-3 py-2 rounded-md bg-slate-100 hover:bg-slate-200"
        >
          Refresh
        </button>
      </div>

      <div className="bg-white border rounded-xl overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 border-b text-left text-slate-600">
            <tr>
              <th className="px-4 py-2 font-medium">Candidate</th>
              <th className="px-4 py-2 font-medium">Job</th>
              <th className="px-4 py-2 font-medium">Score</th>
              <th className="px-4 py-2 font-medium">Rationale</th>
            </tr>
          </thead>
          <tbody className="divide-y">
            {rows.map((r) => (
              <tr key={r.id}>
                <td className="px-4 py-3">
                  {r.candidate_name}{" "}
                  <span className="text-slate-400">#{r.candidate_id}</span>
                </td>
                <td className="px-4 py-3">
                  {r.job_title} <span className="text-slate-400">#{r.job_id}</span>
                </td>
                <td className="px-4 py-3 font-semibold text-slate-900">{r.match_score_1_to_100}</td>
                <td className="px-4 py-3 text-slate-700 max-w-md whitespace-pre-wrap">
                  {r.rationale || "—"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {rows.length === 0 ? (
          <div className="p-4 text-sm text-slate-600">No matches yet. Run a match from Jobs.</div>
        ) : null}
      </div>
    </div>
  );
}
