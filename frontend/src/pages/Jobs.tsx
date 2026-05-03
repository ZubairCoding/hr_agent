 import { useEffect, useMemo, useState } from "react";
 
 import { api } from "../lib/api";
 
 type Job = {
   id: number;
   title: string;
   description?: string | null;
   requirements_text: string;
 };
 
type Candidate = { id: number; full_name: string };

 export function JobsPage() {
   const [items, setItems] = useState<Job[]>([]);
  const [candidates, setCandidates] = useState<Candidate[]>([]);
   const [title, setTitle] = useState("");
   const [description, setDescription] = useState("");
   const [requirements, setRequirements] = useState("");
   const [busy, setBusy] = useState(false);
   const [error, setError] = useState<string | null>(null);
 
  const [candidateId, setCandidateId] = useState<number | "">("");
  const [jobId, setJobId] = useState<number | "">("");
  const [matchResult, setMatchResult] = useState<{ score: number; rationale?: string | null } | null>(
    null,
  );
  const [matchBusy, setMatchBusy] = useState(false);

   const canSubmit = useMemo(
     () => title.trim().length >= 2 && requirements.trim().length >= 20,
     [title, requirements],
   );
 
   async function refresh() {
     const res = await api.get("/jobs");
     setItems(res.data);
   }
 
  async function refreshCandidates() {
    const res = await api.get("/candidates");
    setCandidates(res.data.map((c: any) => ({ id: c.id, full_name: c.full_name })));
  }

   useEffect(() => {
     refresh();
    refreshCandidates();
   }, []);
 
   async function addJob(e: React.FormEvent) {
     e.preventDefault();
     if (!canSubmit) return;
     setBusy(true);
     setError(null);
     try {
       await api.post("/jobs", {
         title,
         description: description || null,
         requirements_text: requirements,
       });
       setTitle("");
       setDescription("");
       setRequirements("");
       await refresh();
     } catch (err: any) {
       setError(err?.response?.data?.detail ?? "Failed to create job");
     } finally {
       setBusy(false);
     }
   }
 
  async function runMatch(e: React.FormEvent) {
    e.preventDefault();
    if (!candidateId || !jobId) return;
    setMatchBusy(true);
    setMatchResult(null);
    try {
      const res = await api.post("/match", {
        candidate_id: candidateId,
        job_id: jobId,
      });
      setMatchResult({ score: res.data.match_score_1_to_100, rationale: res.data.rationale });
    } finally {
      setMatchBusy(false);
    }
  }

   return (
     <div className="space-y-6">
       <div>
         <h2 className="text-lg font-semibold text-slate-900">Jobs</h2>
         <p className="text-sm text-slate-600 mt-1">Create job postings and match candidates.</p>
       </div>
 
       <div className="bg-white border rounded-xl p-4">
         <h3 className="font-medium text-slate-900">Create job</h3>
         <form onSubmit={addJob} className="mt-4 grid gap-3">
           <div className="grid gap-3 sm:grid-cols-2">
             <div>
               <label className="text-sm font-medium text-slate-700">Title</label>
               <input
                 className="mt-1 w-full rounded-md border px-3 py-2"
                 value={title}
                 onChange={(e) => setTitle(e.target.value)}
                 required
               />
             </div>
             <div>
               <label className="text-sm font-medium text-slate-700">Description</label>
               <input
                 className="mt-1 w-full rounded-md border px-3 py-2"
                 value={description}
                 onChange={(e) => setDescription(e.target.value)}
               />
             </div>
           </div>
           <div>
             <label className="text-sm font-medium text-slate-700">Requirements</label>
             <textarea
               className="mt-1 w-full rounded-md border px-3 py-2 min-h-28"
               value={requirements}
               onChange={(e) => setRequirements(e.target.value)}
               required
             />
           </div>
 
           {error ? (
             <div className="text-sm text-red-700 bg-red-50 border border-red-200 rounded-md px-3 py-2">
               {error}
             </div>
           ) : null}
 
           <button
             disabled={busy || !canSubmit}
             className="w-fit rounded-md bg-slate-900 text-white px-4 py-2 text-sm font-medium disabled:opacity-60"
           >
             {busy ? "Saving..." : "Create job"}
           </button>
         </form>
       </div>
 
       <div className="bg-white border rounded-xl overflow-hidden">
         <div className="px-4 py-3 border-b flex items-center justify-between">
           <div className="font-medium text-slate-900">All jobs</div>
           <button
             onClick={refresh}
             className="text-sm px-3 py-2 rounded-md bg-slate-100 hover:bg-slate-200"
           >
             Refresh
           </button>
         </div>
         <div className="divide-y">
           {items.map((j) => (
             <div key={j.id} className="p-4">
               <div className="font-medium text-slate-900">{j.title}</div>
               <div className="text-sm text-slate-600 mt-1">{j.description || "—"}</div>
               <div className="mt-3 text-xs font-medium text-slate-600">Requirements</div>
               <pre className="mt-1 whitespace-pre-wrap text-sm text-slate-700 bg-slate-50 border rounded-lg p-3">
                 {j.requirements_text}
               </pre>
             </div>
           ))}
           {items.length === 0 ? (
             <div className="p-4 text-sm text-slate-600">No jobs yet.</div>
           ) : null}
         </div>
       </div>

      <div className="bg-white border rounded-xl p-4">
        <h3 className="font-medium text-slate-900">AI matching</h3>
        <p className="text-sm text-slate-600 mt-1">Compare a candidate to a job (score 1–100).</p>

        <form onSubmit={runMatch} className="mt-4 grid gap-3">
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="text-sm font-medium text-slate-700">Candidate</label>
              <select
                className="mt-1 w-full rounded-md border px-3 py-2"
                value={candidateId}
                onChange={(e) => setCandidateId(e.target.value ? Number(e.target.value) : "")}
              >
                <option value="">Select candidate…</option>
                {candidates.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.full_name} (#{c.id})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="text-sm font-medium text-slate-700">Job</label>
              <select
                className="mt-1 w-full rounded-md border px-3 py-2"
                value={jobId}
                onChange={(e) => setJobId(e.target.value ? Number(e.target.value) : "")}
              >
                <option value="">Select job…</option>
                {items.map((j) => (
                  <option key={j.id} value={j.id}>
                    {j.title} (#{j.id})
                  </option>
                ))}
              </select>
            </div>
          </div>

          <button
            disabled={matchBusy || !candidateId || !jobId}
            className="w-fit rounded-md bg-slate-900 text-white px-4 py-2 text-sm font-medium disabled:opacity-60"
          >
            {matchBusy ? "Matching..." : "Run match"}
          </button>

          {matchResult ? (
            <div className="bg-slate-50 border rounded-lg p-3">
              <div className="text-xs font-medium text-slate-600">Match score</div>
              <div className="text-3xl font-semibold text-slate-900 mt-1">{matchResult.score}</div>
              {matchResult.rationale ? (
                <div className="mt-2 text-sm text-slate-700">{matchResult.rationale}</div>
              ) : null}
            </div>
          ) : null}
        </form>
      </div>
     </div>
   );
 }
 
