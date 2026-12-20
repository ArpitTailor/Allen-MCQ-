import React, { useState } from "react";
import { motion } from "framer-motion";
import {
  CheckCircle2,
  XCircle,
  MinusCircle,
  RotateCcw,
  Play,
  Printer,
  Download,
  BookOpen,
} from "lucide-react";
import { CircularAccuracy } from "../components/ProgressCharts";

export default function ResultPage({ result, onRetryIncorrect, onStartNewTest }) {
  const [filter, setFilter] = useState("all");
  const [openExp, setOpenExp] = useState({});

  if (!result) {
    return (
      <div className="bg-white rounded-2xl p-8 text-center border border-slate-200">
        <p className="text-slate-600">No submitted test result selected.</p>
        <button
          onClick={onStartNewTest}
          className="mt-4 px-5 py-2.5 rounded-xl bg-navy-800 text-white text-sm font-semibold"
        >
          Start New Test
        </button>
      </div>
    );
  }

  const summary = result.summary || {};
  const reviewItems = result.review_items || [];
  const filteredItems = reviewItems.filter((item) =>
    filter === "all" ? true : item.status === filter
  );

  const handleDownloadReport = () => {
    const lines = [
      "ALLEN'S KEYNOTES — PRACTICE TEST REPORT",
      `Attempt ID: ${result.attempt_id}`,
      `Date: ${new Date(result.submitted_at || Date.now()).toLocaleString()}`,
      `Total Questions: ${summary.total_questions}`,
      `Attempted: ${summary.attempted_count}`,
      `Correct Answers: ${summary.correct_count}`,
      `Wrong Answers: ${summary.wrong_count}`,
      `Unanswered: ${summary.unanswered_count}`,
      `Accuracy: ${summary.accuracy_percentage}%`,
      `Performance: ${summary.performance_percentage}%`,
      "",
      "--- QUESTION REVIEW ---",
      ...reviewItems.map(
        (item, i) =>
          `\nQ${i + 1}. ${item.question}\n` +
          `Selected: ${item.selected_option || "None"} | Correct: ${item.correct_option} (${item.status.toUpperCase()})\n` +
          `Remedy: ${item.remedy} (PDF Page ${item.page_number})\n` +
          `Explanation: ${item.explanation}`
      ),
    ];
    const blob = new Blob([lines.join("\n")], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `allens-keynotes-report-${result.attempt_id}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className="space-y-6"
    >
      {/* Result Overview Card */}
      <section className="bg-white rounded-3xl border border-slate-200 shadow-card p-6 sm:p-8">
        <div className="flex flex-col md:flex-row items-center justify-between gap-6">
          <div className="flex items-center gap-6">
            <CircularAccuracy
              percentage={summary.accuracy_percentage || 0}
              size={136}
              strokeWidth={12}
              label="Accuracy"
            />
            <div>
              <span className="inline-block px-3 py-1 rounded-full text-xs font-bold bg-skyaccent-100 text-navy-800 mb-2">
                Performance Report
              </span>
              <h1 className="text-2xl font-bold text-navy-800">
                Score: {summary.total_score || 0} / {summary.total_questions || 0}
              </h1>
              <p className="text-sm text-slate-600 mt-1">
                Overall Performance: <strong>{summary.performance_percentage || 0}%</strong> • Accuracy:{" "}
                <strong>{summary.accuracy_percentage || 0}%</strong>
              </p>
            </div>
          </div>

          <div className="no-print flex flex-wrap items-center gap-2.5">
            {(summary.incorrect_question_uids?.length || 0) > 0 && (
              <button
                onClick={() => onRetryIncorrect(summary.incorrect_question_uids)}
                className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-amber-500 hover:bg-amber-600 text-white text-xs sm:text-sm font-bold shadow-xs"
              >
                <RotateCcw className="w-4 h-4" />
                <span>Retry Incorrect ({summary.incorrect_question_uids.length})</span>
              </button>
            )}
            <button
              onClick={onStartNewTest}
              className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-navy-800 hover:bg-navy-700 text-white text-xs sm:text-sm font-bold"
            >
              <Play className="w-4 h-4 fill-current" />
              <span>Start New Test</span>
            </button>
            <button
              onClick={handleDownloadReport}
              className="inline-flex items-center gap-1.5 px-3.5 py-2.5 rounded-xl border border-slate-300 hover:bg-slate-50 text-slate-700 text-xs sm:text-sm font-semibold"
            >
              <Download className="w-4 h-4" />
              <span>Download</span>
            </button>
            <button
              onClick={() => window.print()}
              className="inline-flex items-center gap-1.5 px-3.5 py-2.5 rounded-xl border border-slate-300 hover:bg-slate-50 text-slate-700 text-xs sm:text-sm font-semibold"
            >
              <Printer className="w-4 h-4" />
              <span>Print</span>
            </button>
          </div>
        </div>

        {/* Summary Metric Cards */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-6">
          <div className="p-4 rounded-2xl bg-slate-50 border border-slate-200/80">
            <div className="text-xs text-slate-500 font-medium">Attempted</div>
            <div className="text-xl font-bold text-navy-800 mt-1">
              {summary.attempted_count || 0}
            </div>
          </div>
          <div className="p-4 rounded-2xl bg-emerald-50 border border-emerald-200">
            <div className="text-xs text-emerald-700 font-medium">Correct Answers</div>
            <div className="text-xl font-bold text-emerald-700 mt-1">
              {summary.correct_count || 0}
            </div>
          </div>
          <div className="p-4 rounded-2xl bg-red-50 border border-red-200">
            <div className="text-xs text-red-700 font-medium">Wrong Answers</div>
            <div className="text-xl font-bold text-red-700 mt-1">
              {summary.wrong_count || 0}
            </div>
          </div>
          <div className="p-4 rounded-2xl bg-amber-50 border border-amber-200">
            <div className="text-xs text-amber-800 font-medium">Unanswered</div>
            <div className="text-xl font-bold text-amber-800 mt-1">
              {summary.unanswered_count || 0}
            </div>
          </div>
        </div>
      </section>

      {/* Review Filter Tabs */}
      <section className="space-y-4">
        <div className="no-print flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-lg font-bold text-navy-800">Question-by-Question Review</h2>
          <div className="flex flex-wrap gap-1.5 bg-white p-1 rounded-xl border border-slate-200">
            {[
              { id: "all", label: `All (${reviewItems.length})` },
              { id: "correct", label: `Correct (${summary.correct_count || 0})` },
              { id: "wrong", label: `Wrong (${summary.wrong_count || 0})` },
              { id: "unanswered", label: `Unanswered (${summary.unanswered_count || 0})` },
            ].map((tab) => (
              <button
                key={tab.id}
                onClick={() => setFilter(tab.id)}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors ${
                  filter === tab.id
                    ? "bg-navy-800 text-white"
                    : "text-slate-600 hover:bg-slate-100"
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>
        </div>

        {filteredItems.map((item, idx) => {
          const isOpen = openExp[item.question_uid] ?? true;
          return (
            <div
              key={item.question_uid}
              className="print-break-inside-avoid bg-white rounded-2xl border border-slate-200 shadow-card p-5 space-y-3"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-bold px-2.5 py-1 rounded-full bg-navy-800 text-white">
                    Q{idx + 1}
                  </span>
                  <span className="text-xs font-medium text-slate-500">
                    {item.remedy} • Page {item.page_number}
                  </span>
                </div>
                {item.status === "correct" ? (
                  <span className="inline-flex items-center gap-1 text-xs font-bold text-emerald-700 bg-emerald-50 px-2.5 py-1 rounded-full">
                    <CheckCircle2 className="w-3.5 h-3.5" /> Correct
                  </span>
                ) : item.status === "wrong" ? (
                  <span className="inline-flex items-center gap-1 text-xs font-bold text-red-700 bg-red-50 px-2.5 py-1 rounded-full">
                    <XCircle className="w-3.5 h-3.5" /> Wrong
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1 text-xs font-bold text-amber-700 bg-amber-50 px-2.5 py-1 rounded-full">
                    <MinusCircle className="w-3.5 h-3.5" /> Unanswered
                  </span>
                )}
              </div>

              <p className="font-semibold text-slate-900">{item.question}</p>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-sm">
                {["A", "B", "C", "D"].map((letter) => {
                  const isCorr = item.correct_option === letter;
                  const isSelWrong = item.selected_option === letter && !isCorr;
                  return (
                    <div
                      key={letter}
                      className={`px-3 py-2 rounded-xl border ${
                        isCorr
                          ? "bg-emerald-50 border-emerald-400 text-emerald-900 font-semibold"
                          : isSelWrong
                          ? "bg-red-50 border-red-400 text-red-900 font-semibold"
                          : "bg-slate-50 border-slate-200 text-slate-600"
                      }`}
                    >
                      {letter}. {item.options?.[letter]}
                    </div>
                  );
                })}
              </div>

              <div className="pt-2">
                <button
                  type="button"
                  onClick={() =>
                    setOpenExp((prev) => ({ ...prev, [item.question_uid]: !isOpen }))
                  }
                  className="no-print inline-flex items-center gap-1.5 text-xs font-semibold text-skyaccent-600 hover:text-navy-800"
                >
                  <BookOpen className="w-3.5 h-3.5" />
                  <span>{isOpen ? "Hide Explanation" : "Read Explanation Again"}</span>
                </button>
                {isOpen && (
                  <div className="mt-2 p-3.5 rounded-xl bg-skyaccent-50 border border-skyaccent-200 text-xs sm:text-sm text-slate-700 leading-relaxed">
                    {item.explanation}
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </section>
    </motion.div>
  );
}

