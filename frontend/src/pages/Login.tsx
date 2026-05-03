 import { useState } from "react";
 import { useNavigate } from "react-router-dom";
 
 import { useAuth } from "../lib/auth";
 
 export function LoginPage() {
   const nav = useNavigate();
   const { login, register } = useAuth();
   const [email, setEmail] = useState("");
   const [password, setPassword] = useState("");
   const [mode, setMode] = useState<"login" | "register">("login");
   const [error, setError] = useState<string | null>(null);
   const [loading, setLoading] = useState(false);
 
   async function submit(e: React.FormEvent) {
     e.preventDefault();
     setError(null);
     setLoading(true);
     try {
       if (mode === "login") await login(email, password);
       else await register(email, password);
       nav("/", { replace: true });
     } catch (err: any) {
       setError(err?.response?.data?.detail ?? "Authentication failed");
     } finally {
       setLoading(false);
     }
   }
 
   return (
     <div className="min-h-full grid place-items-center py-16">
       <div className="w-full max-w-md bg-white border rounded-xl p-6 shadow-sm">
         <h1 className="text-xl font-semibold text-slate-900">HR Agent</h1>
         <p className="text-sm text-slate-600 mt-1">
           {mode === "login" ? "Sign in to your dashboard" : "Create an account"}
         </p>
 
         <form onSubmit={submit} className="mt-6 space-y-3">
           <div>
             <label className="text-sm font-medium text-slate-700">Email</label>
             <input
               className="mt-1 w-full rounded-md border px-3 py-2"
               value={email}
               onChange={(e) => setEmail(e.target.value)}
               type="email"
               required
             />
           </div>
           <div>
             <label className="text-sm font-medium text-slate-700">Password</label>
             <input
               className="mt-1 w-full rounded-md border px-3 py-2"
               value={password}
               onChange={(e) => setPassword(e.target.value)}
               type="password"
               required
               minLength={8}
             />
           </div>
           {error ? (
             <div className="text-sm text-red-700 bg-red-50 border border-red-200 rounded-md px-3 py-2">
               {error}
             </div>
           ) : null}
           <button
             disabled={loading}
             className="w-full rounded-md bg-slate-900 text-white py-2 font-medium disabled:opacity-60"
           >
             {loading ? "Please wait..." : mode === "login" ? "Login" : "Register"}
           </button>
         </form>
 
         <div className="mt-4 text-sm text-slate-600">
           {mode === "login" ? "No account?" : "Already have an account?"}{" "}
           <button
             className="font-medium text-slate-900 underline"
             onClick={() => setMode((m) => (m === "login" ? "register" : "login"))}
           >
             {mode === "login" ? "Register" : "Login"}
           </button>
         </div>
       </div>
     </div>
   );
 }
 
