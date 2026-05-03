 import { useEffect, useState } from "react";
 
 import { api } from "../lib/api";
 
 export function DashboardPage() {
   const [stats, setStats] = useState<{ candidates: number; jobs: number } | null>(null);
 
   useEffect(() => {
     (async () => {
       const [c, j] = await Promise.all([api.get("/candidates"), api.get("/jobs")]);
       setStats({ candidates: c.data.length, jobs: j.data.length });
     })();
   }, []);
 
   return (
     <div>
       <h2 className="text-lg font-semibold text-slate-900">Dashboard</h2>
       <p className="text-sm text-slate-600 mt-1">Overview of your recruitment pipeline.</p>
 
       <div className="mt-6 grid gap-4 grid-cols-1 sm:grid-cols-2">
         <div className="bg-white border rounded-xl p-4">
           <div className="text-sm text-slate-600">Candidates</div>
           <div className="text-3xl font-semibold text-slate-900 mt-2">
             {stats ? stats.candidates : "—"}
           </div>
         </div>
         <div className="bg-white border rounded-xl p-4">
           <div className="text-sm text-slate-600">Jobs</div>
           <div className="text-3xl font-semibold text-slate-900 mt-2">
             {stats ? stats.jobs : "—"}
           </div>
         </div>
       </div>
     </div>
   );
 }
 
