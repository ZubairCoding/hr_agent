 import { useEffect, useMemo, useState } from "react";
 
 import { api } from "../lib/api";
 
 type Candidate = {
   id: number;
   full_name: string;
   email?: string | null;
   phone?: string | null;
   cv_text?: string | null;
   analysis?: {
     skills: string[];
     score_1_to_10: number;
     experience_level: string;
     suggested_roles: string[];
     summary?: string | null;
   } | null;
 };
 
 export function CandidatesPage() {
   const [items, setItems] = useState<Candidate[]>([]);
   const [loading, setLoading] = useState(false);
   const [error, setError] = useState<string | null>(null);
 
   const [fullName, setFullName] = useState("");
   const [email, setEmail] = useState("");
   const [phone, setPhone] = useState("");
   const [cvText, setCvText] = useState("");
 
   const canSubmit = useMemo(() => fullName.trim().length >= 2, [fullName]);
 
   async function refresh() {
     const res = await api.get("/candidates");
     setItems(res.data);
   }
 
   useEffect(() => {
     refresh();
   }, []);
 
   async function addCandidate(e: React.FormEvent) {
     e.preventDefault();
     if (!canSubmit) return;
     setError(null);
     setLoading(true);
     try {
       await api.post("/candidates", {
         full_name: fullName,
         email: email || null,
         phone: phone || null,
         cv_text: cvText || null,
       });
       setFullName("");
       setEmail("");
       setPhone("");
       setCvText("");
       await refresh();
     } catch (err: any) {
       setError(err?.response?.data?.detail ?? "Failed to create candidate");
     } finally {
       setLoading(false);
     }
   }
 
   async function uploadCv(candidateId: number, newCvText: string) {
     await api.post(`/candidates/${candidateId}/cv`, { cv_text: newCvText });
     await refresh();
   }
 
   return (
     <div className="space-y-6">
       <div>
         <h2 className="text-lg font-semibold text-slate-900">Candidates</h2>
         <p className="text-sm text-slate-600 mt-1">Create candidates and run AI CV analysis.</p>
       </div>
 
       <div className="bg-white border rounded-xl p-4">
         <h3 className="font-medium text-slate-900">Add candidate</h3>
         <form onSubmit={addCandidate} className="mt-4 grid gap-3">
           <div className="grid gap-3 sm:grid-cols-3">
             <div className="sm:col-span-1">
               <label className="text-sm font-medium text-slate-700">Full name</label>
               <input
                 className="mt-1 w-full rounded-md border px-3 py-2"
                 value={fullName}
                 onChange={(e) => setFullName(e.target.value)}
                 required
               />
             </div>
             <div>
               <label className="text-sm font-medium text-slate-700">Email</label>
               <input
                 className="mt-1 w-full rounded-md border px-3 py-2"
                 value={email}
                 onChange={(e) => setEmail(e.target.value)}
                 type="email"
               />
             </div>
             <div>
               <label className="text-sm font-medium text-slate-700">Phone</label>
               <input
                 className="mt-1 w-full rounded-md border px-3 py-2"
                 value={phone}
                 onChange={(e) => setPhone(e.target.value)}
               />
             </div>
           </div>
 
           <div>
             <label className="text-sm font-medium text-slate-700">CV text</label>
             <textarea
               className="mt-1 w-full rounded-md border px-3 py-2 min-h-28"
               value={cvText}
               onChange={(e) => setCvText(e.target.value)}
               placeholder="Paste CV text (optional)"
             />
             <div className="text-xs text-slate-500 mt-1">
               Tip: you can add CV later and trigger analysis.
             </div>
           </div>
 
           {error ? (
             <div className="text-sm text-red-700 bg-red-50 border border-red-200 rounded-md px-3 py-2">
               {error}
             </div>
           ) : null}
 
           <button
             disabled={loading || !canSubmit}
             className="w-fit rounded-md bg-slate-900 text-white px-4 py-2 text-sm font-medium disabled:opacity-60"
           >
             {loading ? "Saving..." : "Create candidate"}
           </button>
         </form>
       </div>
 
       <div className="bg-white border rounded-xl overflow-hidden">
         <div className="px-4 py-3 border-b flex items-center justify-between">
           <div className="font-medium text-slate-900">All candidates</div>
           <button
             onClick={refresh}
             className="text-sm px-3 py-2 rounded-md bg-slate-100 hover:bg-slate-200"
           >
             Refresh
           </button>
         </div>
         <div className="divide-y">
           {items.map((c) => (
             <CandidateRow key={c.id} c={c} onUploadCv={uploadCv} />
           ))}
           {items.length === 0 ? (
             <div className="p-4 text-sm text-slate-600">No candidates yet.</div>
           ) : null}
         </div>
       </div>
     </div>
   );
 }
 
 function CandidateRow({
   c,
   onUploadCv,
 }: {
   c: Candidate;
   onUploadCv: (candidateId: number, cvText: string) => Promise<void>;
 }) {
   const [cv, setCv] = useState(c.cv_text || "");
   const [busy, setBusy] = useState(false);
 
   async function submitCv() {
     setBusy(true);
     try {
       await onUploadCv(c.id, cv);
     } finally {
       setBusy(false);
     }
   }
 
   return (
     <div className="p-4 grid gap-3">
       <div className="flex items-start justify-between gap-3">
         <div>
           <div className="font-medium text-slate-900">{c.full_name}</div>
           <div className="text-sm text-slate-600">
             {c.email || "—"} · {c.phone || "—"}
           </div>
         </div>
         <div className="text-right">
           <div className="text-xs text-slate-500">AI score / level</div>
           <div className="text-2xl font-semibold text-slate-900">
             {c.analysis?.score_1_to_10 ?? "—"}
           </div>
           <div className="text-xs text-slate-600 mt-1">
             {c.analysis?.experience_level ?? "—"}
           </div>
         </div>
       </div>
 
       <div className="grid gap-2 sm:grid-cols-2">
         <div className="bg-slate-50 border rounded-lg p-3">
           <div className="text-xs font-medium text-slate-600">Skills</div>
           <div className="mt-2 flex flex-wrap gap-2">
             {(c.analysis?.skills || []).slice(0, 8).map((s) => (
               <span
                 key={s}
                 className="text-xs bg-white border rounded-full px-2 py-1 text-slate-700"
               >
                 {s}
               </span>
             ))}
             {!c.analysis?.skills?.length ? (
               <span className="text-sm text-slate-500">—</span>
             ) : null}
           </div>
         </div>
 
         <div className="bg-slate-50 border rounded-lg p-3">
           <div className="text-xs font-medium text-slate-600">Suggested roles</div>
           <div className="mt-2 text-sm text-slate-700">
             {c.analysis?.suggested_roles?.length
               ? c.analysis.suggested_roles.join(", ")
               : "—"}
           </div>
           {c.analysis?.summary ? (
             <div className="mt-2 text-xs text-slate-600">{c.analysis.summary}</div>
           ) : null}
         </div>
       </div>
 
       <div>
         <div className="text-xs font-medium text-slate-600">CV text (paste to analyze)</div>
         <textarea
           className="mt-1 w-full rounded-md border px-3 py-2 min-h-24"
           value={cv}
           onChange={(e) => setCv(e.target.value)}
         />
         <div className="mt-2">
           <button
             disabled={busy || cv.trim().length < 30}
             onClick={submitCv}
             className="text-sm px-3 py-2 rounded-md bg-slate-900 text-white disabled:opacity-60"
           >
             {busy ? "Submitting..." : "Upload CV & queue analysis"}
           </button>
           <span className="ml-3 text-xs text-slate-500">
             Analysis runs via Redis worker; refresh after a few seconds.
           </span>
         </div>
       </div>
     </div>
   );
 }
 
