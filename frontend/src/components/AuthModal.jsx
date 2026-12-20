import React, { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { X, Loader2 } from "lucide-react";
import { api, clearAuthSession } from "../services/api";

export default function AuthModal({ open, onClose, user, onAuthSuccess }) {
  const [mode, setMode] = useState("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const data =
        mode === "register"
          ? await api.register({ name, email, password })
          : await api.login({ email, password });
      onAuthSuccess(data.user);
      onClose();
    } catch (err) {
      setError(err.message || "Authentication failed.");
    } finally {
      setLoading(false);
    }
  };

  const handleSwitchToGuest = async () => {
    clearAuthSession();
    const data = await api.ensureGuestSession();
    onAuthSuccess(data.user);
    onClose();
  };

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4"
        >
          <motion.div
            initial={{ scale: 0.95, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            exit={{ scale: 0.95, opacity: 0 }}
            className="bg-white rounded-2xl max-w-md w-full p-6 shadow-2xl border border-slate-200 relative"
          >
            <button
              onClick={onClose}
              className="absolute right-4 top-4 p-1.5 rounded-lg text-slate-400 hover:bg-slate-100"
            >
              <X className="w-5 h-5" />
            </button>

            <h2 className="text-xl font-bold text-navy-800">
              {user && !user.is_guest
                ? "Student Account"
                : mode === "register"
                ? "Create Student Account"
                : "Sign In to Sync Progress"}
            </h2>
            <p className="text-xs text-slate-500 mt-1">
              {user && !user.is_guest
                ? `Signed in as ${user.name} (${user.email})`
                : "Optional: sign in to keep your MCQ history and accuracy synced across devices."}
            </p>

            {user && !user.is_guest ? (
              <div className="mt-5 space-y-3">
                <button
                  onClick={handleSwitchToGuest}
                  className="w-full py-2.5 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-700 text-sm font-semibold"
                >
                  Sign Out (Switch to Guest)
                </button>
              </div>
            ) : (
              <>
                <div className="flex gap-2 mt-4 bg-slate-100 p-1 rounded-xl">
                  <button
                    type="button"
                    onClick={() => setMode("login")}
                    className={`flex-1 py-1.5 text-xs font-semibold rounded-lg ${
                      mode === "login" ? "bg-white text-navy-800 shadow-xs" : "text-slate-500"
                    }`}
                  >
                    Sign In
                  </button>
                  <button
                    type="button"
                    onClick={() => setMode("register")}
                    className={`flex-1 py-1.5 text-xs font-semibold rounded-lg ${
                      mode === "register" ? "bg-white text-navy-800 shadow-xs" : "text-slate-500"
                    }`}
                  >
                    Register
                  </button>
                </div>

                <form onSubmit={handleSubmit} className="mt-4 space-y-3">
                  {mode === "register" && (
                    <div>
                      <label className="block text-xs font-medium text-slate-600 mb-1">
                        Full Name
                      </label>
                      <input
                        type="text"
                        required
                        value={name}
                        onChange={(e) => setName(e.target.value)}
                        placeholder="e.g., Dr. Ananya Sharma"
                        className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:border-skyaccent-500"
                      />
                    </div>
                  )}
                  <div>
                    <label className="block text-xs font-medium text-slate-600 mb-1">
                      Email
                    </label>
                    <input
                      type="email"
                      required
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder="student@example.com"
                      className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:border-skyaccent-500"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-600 mb-1">
                      Password
                    </label>
                    <input
                      type="password"
                      required
                      minLength={6}
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder="Minimum 6 characters"
                      className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:border-skyaccent-500"
                    />
                  </div>
                  {error && <p className="text-xs text-red-600">{error}</p>}
                  <button
                    type="submit"
                    disabled={loading}
                    className="w-full py-2.5 rounded-xl bg-navy-800 hover:bg-navy-700 text-white text-sm font-semibold flex items-center justify-center gap-2"
                  >
                    {loading && <Loader2 className="w-4 h-4 animate-spin" />}
                    <span>{mode === "register" ? "Create Account" : "Sign In"}</span>
                  </button>
                </form>
              </>
            )}
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

