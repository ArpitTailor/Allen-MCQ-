import React, { useState } from "react";
import { motion } from "framer-motion";
import {
  History,
  CheckCircle2,
  XCircle,
  ArrowRight,
  RotateCcw,
  BookOpen,
  Eye,
} from "lucide-react";

const LETTERS = ["A", "B", "C", "D"];

export default function HistoryPage({
  history,
  practisedData,
  foldersData,
  onViewResult,
  onResumePractice,
  onRetryIncorrect,
}) {
  const [activeSubTab, setActiveSubTab] = useState("practised");
  const [statusFilter, setStatusFilter] = useState("all");
  const [folderFilter, setFolderFilter] = useState("all");
  const [openExp, setOpenExp] = useState({});

  const attempts = history?.attempts || [];
  const items = practisedData?.items || [];
  const wrongUids = practisedData?.wrong_question_uids || [];

  const filteredItems = items.filter((item) => {
    if (statusFilter === "correct" && !item.is_correct) return false;
    if (statusFilter === "wrong" && item.is_correct) return false;
    if (folderFilter !== "all" && item.folder !== folderFilter) return false;
    return true;
  });

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      className="space-y-6"
    >
      {/* Top Action Header */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-card p-5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2 bg-slate-100 p-1 rounded-xl">
          <button
            onClick={() => setActiveSubTab("practised")}
            className={`inline-flex items-center gap-1.5 px-4 py-2 rounded-lg text-xs sm:text-sm font-bold transition-colors ${
              activeSubTab === "practised"
                ? "bg-navy-800 text-white"
                : "text-slate-600 hover:text-navy-800"
            }`}
          >
            <Eye className="w-4 h-4" />
            <span>Practised MCQs ({practisedData?.total_practised || 0})</span>
          </button>
          <button
            onClick={() => setActiveSubTab("sessions")}
            className={`inline-flex items-center gap-1.5 px-4 py-2 rounded-lg text-xs sm:text-sm font-bold transition-colors ${
              activeSubTab === "sessions"
                ? "bg-navy-800 text-white"
                : "text-slate-600 hover:text-navy-800"
            }`}
          >
            <History className="w-4 h-4" />
            <span>Test Sessions ({attempts.length})</span>
          </button>
        </div>

        {wrongUids.length > 0 && (
          <button
            onClick={() => onRetryIncorrect(wrongUids)}
            className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-amber-500 hover:bg-amber-600 text-white text-xs sm:text-sm font-bold shadow-xs"
          >
            <RotateCcw className="w-4 h-4" />
            <span>Retry Wrong MCQs ({wrongUids.length})</span>
          </button>
        )}
      </div>

      {activeSubTab === "practised" ? (
        <section className="bg-white rounded-2xl border border-slate-200 shadow-card p-5 sm:p-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h1 className="text-lg font-bold text-navy-800">
              All Practised MCQs Review
            </h1>

            <div className="flex flex-wrap items-center gap-2">
              {[
                { id: "all", label: `All (${items.length})` },
                { id: "correct", label: `Correct (${practisedData?.total_correct || 0})` },
                { id: "wrong", label: `Wrong (${practisedData?.total_wrong || 0})` },
              ].map((f) => (
                <button
                  key={f.id}
                  onClick={() => setStatusFilter(f.id)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-colors ${
                    statusFilter === f.id
                      ? "bg-navy-800 text-white"
                      : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                  }`}
                >
                  {f.label}
                </button>
              ))}

              <select
                value={folderFilter}
                onChange={(e) => setFolderFilter(e.target.value)}
                className="px-3 py-1.5 rounded-lg border border-slate-200 bg-white text-xs font-semibold text-navy-800"
              >
                <option value="all">All 9 Topics</option>
                {(foldersData?.folders || []).map((fld) => (
                  <option key={fld.id} value={fld.id}>
                    {fld.name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {filteredItems.length === 0 ? (
            <p className="text-sm text-slate-500 py-8 text-center">
              No practised MCQs found matching this filter yet.
            </p>
          ) : (
            <div className="space-y-4">
              {filteredItems.map((item, idx) => {
                const isOpen = Boolean(openExp[item.question_uid]);
                return (
                  <div
                    key={item.question_uid}
                    className="p-4 rounded-xl border border-slate-200 space-y-3"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2 text-xs font-bold">
                        {item.is_correct ? (
                          <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                        ) : (
                          <XCircle className="w-4 h-4 text-red-600" />
                        )}
                        <span className="text-navy-800">Practised #{idx + 1}</span>
                        <span className="px-2 py-0.5 rounded-full bg-skyaccent-100 text-navy-800 font-semibold">
                          {item.folder}
                        </span>
                      </div>
                      <span className="text-xs text-slate-500">
                        Your Pick: <strong>{item.selected_option}</strong> • Correct:{" "}
                        <strong className="text-emerald-700">{item.correct_option}</strong>
                      </span>
                    </div>

                    <p className="text-sm sm:text-base font-semibold text-slate-900 whitespace-pre-line">
                      {item.question}
                    </p>

                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5 text-xs sm:text-sm">
                      {LETTERS.map((ltr) => {
                        const isCorr = item.correct_option === ltr;
                        const isWrongPick = !item.is_correct && item.selected_option === ltr;
                        return (
                          <div
                            key={ltr}
                            className={`px-3 py-2 rounded-lg border ${
                              isCorr
                                ? "bg-emerald-50 border-emerald-300 text-emerald-950 font-semibold"
                                : isWrongPick
                                ? "bg-red-50 border-red-300 text-red-900"
                                : "bg-slate-50 border-slate-200 text-slate-600"
                            }`}
                          >
                            {ltr}. {item.options?.[ltr]}
                          </div>
                        );
                      })}
                    </div>

                    <div className="flex items-center justify-between pt-1">
                      <button
                        type="button"
                        onClick={() =>
                          setOpenExp((prev) => ({
                            ...prev,
                            [item.question_uid]: !prev[item.question_uid],
                          }))
                        }
                        className="inline-flex items-center gap-1.5 text-xs font-bold text-skyaccent-700 hover:text-navy-800"
                      >
                        <BookOpen className="w-3.5 h-3.5" />
                        <span>{isOpen ? "Hide Explanation" : "Show Explanation"}</span>
                      </button>

                      {!item.is_correct && (
                        <button
                          type="button"
                          onClick={() => onRetryIncorrect([item.question_uid])}
                          className="inline-flex items-center gap-1 text-xs font-bold text-amber-700 hover:text-amber-900"
                        >
                          <RotateCcw className="w-3.5 h-3.5" />
                          <span>Retry This MCQ</span>
                        </button>
                      )}
                    </div>

                    {isOpen && (
                      <div className="p-3 rounded-lg bg-skyaccent-50 border border-skyaccent-200 text-xs text-slate-700 space-y-1">
                        <div className="font-bold text-navy-800">
                          {item.remedy} • PDF Page {item.page_number}
                        </div>
                        <p>{item.explanation}</p>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </section>
      ) : (
        <section className="bg-white rounded-2xl border border-slate-200 shadow-card p-5 sm:p-6">
          <div className="flex items-center gap-2.5 mb-4">
            <History className="w-5 h-5 text-navy-800" />
            <h1 className="text-lg font-bold text-navy-800">Test Sessions</h1>
          </div>

          {attempts.length === 0 ? (
            <p className="text-sm text-slate-500 py-4">No test sessions recorded yet.</p>
          ) : (
            <div className="space-y-3">
              {attempts.map((att) => {
                const summary = att.summary;
                const submitted = att.status === "submitted";
                return (
                  <div
                    key={att.attempt_id}
                    className="p-4 rounded-xl border border-slate-200 flex flex-wrap items-center justify-between gap-3 hover:border-skyaccent-300 transition-colors"
                  >
                    <div>
                      <div className="font-semibold text-sm text-navy-800 capitalize">
                        {att.settings?.folder && att.settings.folder !== "all"
                          ? att.settings.folder
                          : att.settings?.mode || "All Topics"}
                      </div>
                      <div className="text-xs text-slate-500 mt-0.5">
                        {new Date(att.started_at).toLocaleString()}
                        {submitted
                          ? ` • Score: ${summary?.correct_count || 0}/${summary?.total_questions || 0} (${summary?.accuracy_percentage || 0}%)`
                          : ` • ${Object.keys(att.answers || {}).length} answered`}
                      </div>
                    </div>
                    <button
                      onClick={() =>
                        submitted ? onViewResult(att.attempt_id) : onResumePractice()
                      }
                      className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-navy-50 hover:bg-navy-100 text-navy-800 text-xs font-bold"
                    >
                      <span>{submitted ? "Open Report" : "Continue"}</span>
                      <ArrowRight className="w-3.5 h-3.5" />
                    </button>
                  </div>
                );
              })}
            </div>
          )}
        </section>
      )}
    </motion.div>
  );
}
