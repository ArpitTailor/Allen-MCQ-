import React from "react";
import { Home, PlayCircle, SlidersHorizontal, History, FileText } from "lucide-react";

const NAV_ITEMS = [
  { id: "dashboard", label: "Home", icon: Home },
  { id: "practice", label: "Practice", icon: PlayCircle },
  { id: "settings", label: "Topics", icon: SlidersHorizontal },
  { id: "history", label: "History", icon: History },
  { id: "pdf", label: "PDF", icon: FileText },
];

export default function BottomNav({ activeTab, onNavigate }) {
  return (
    <nav className="no-print md:hidden fixed bottom-0 inset-x-0 z-30 bg-white/95 backdrop-blur-md border-t border-slate-200 shadow-[0_-4px_20px_rgba(15,42,74,0.08)]">
      <div className="grid grid-cols-5 h-16 max-w-lg mx-auto">
        {NAV_ITEMS.map(({ id, label, icon: Icon }) => {
          const active = activeTab === id;
          return (
            <button
              key={id}
              onClick={() => onNavigate(id)}
              className={`flex flex-col items-center justify-center gap-0.5 text-[11px] font-medium transition-colors ${
                active ? "text-navy-800" : "text-slate-500 hover:text-navy-700"
              }`}
            >
              <div
                className={`p-1.5 rounded-xl transition-colors ${
                  active ? "bg-skyaccent-100 text-navy-800" : ""
                }`}
              >
                <Icon className="w-5 h-5" />
              </div>
              <span className={active ? "font-semibold" : ""}>{label}</span>
            </button>
          );
        })}
      </div>
    </nav>
  );
}

