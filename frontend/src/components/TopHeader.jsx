import React from "react";
import { BookOpenCheck, Download, Send, UserCheck, User } from "lucide-react";

export default function TopHeader({
  activeTab,
  onNavigate,
  user,
  onOpenAuth,
  canInstall,
  isInstalled,
  isIOS,
  onInstallClick,
  hasActiveTest,
  onRequestSubmitTest,
}) {
  return (
    <header className="no-print sticky top-0 z-30 bg-navy-800 text-white shadow-md">
      <div className="max-w-5xl mx-auto px-4 h-16 flex items-center justify-between gap-2">
        <button
          onClick={() => onNavigate("dashboard")}
          className="flex items-center gap-2.5 text-left focus:outline-none"
        >
          <div className="w-9 h-9 rounded-xl bg-navy-700 border border-skyaccent-400/30 flex items-center justify-center shrink-0">
            <BookOpenCheck className="w-5 h-5 text-skyaccent-400" />
          </div>
          <div>
            <div className="font-bold text-sm sm:text-base leading-tight">
              Allen's Keynotes
            </div>
            <div className="text-[11px] text-skyaccent-100/80 leading-tight hidden sm:block">
              AI Unlimited MCQ Practice
            </div>
          </div>
        </button>

        {/* Desktop navigation */}
        <nav className="hidden md:flex items-center gap-1 bg-navy-900/40 p-1 rounded-xl">
          {[
            { id: "dashboard", label: "Dashboard" },
            { id: "practice", label: "Practice" },
            { id: "settings", label: "Settings" },
            { id: "history", label: "History" },
            { id: "pdf", label: "PDF Source" },
          ].map((item) => (
            <button
              key={item.id}
              onClick={() => onNavigate(item.id)}
              className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                activeTab === item.id
                  ? "bg-skyaccent-500 text-white shadow-sm"
                  : "text-slate-200 hover:bg-navy-700/70"
              }`}
            >
              {item.label}
            </button>
          ))}
        </nav>

        <div className="flex items-center gap-2">
          {hasActiveTest && activeTab === "practice" && (
            <button
              onClick={onRequestSubmitTest}
              className="flex items-center gap-1.5 bg-emerald-500 hover:bg-emerald-600 text-white text-xs sm:text-sm font-semibold px-3 py-1.5 rounded-xl shadow transition-colors"
            >
              <Send className="w-3.5 h-3.5" />
              <span>Submit Test</span>
            </button>
          )}

          {!isInstalled && (canInstall || isIOS) && (
            <button
              onClick={onInstallClick}
              title="Install App"
              className="flex items-center gap-1.5 bg-skyaccent-500/20 hover:bg-skyaccent-500/30 border border-skyaccent-400/40 text-skyaccent-100 text-xs font-medium px-2.5 py-1.5 rounded-xl transition-colors"
            >
              <Download className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">Install App</span>
            </button>
          )}

          <button
            onClick={onOpenAuth}
            className="flex items-center gap-1.5 bg-navy-700 hover:bg-navy-500/60 text-slate-100 text-xs font-medium px-2.5 py-1.5 rounded-xl border border-white/10 transition-colors"
          >
            {user && !user.is_guest ? (
              <UserCheck className="w-3.5 h-3.5 text-skyaccent-400" />
            ) : (
              <User className="w-3.5 h-3.5 text-slate-300" />
            )}
            <span className="max-w-[90px] truncate">
              {user?.name || "Student"}
            </span>
          </button>
        </div>
      </div>
    </header>
  );
}

