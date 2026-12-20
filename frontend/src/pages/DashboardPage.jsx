import React from "react";
import { motion } from "framer-motion";
import {
  Play,
  RotateCcw,
  CheckCircle2,
  Target,
  HelpCircle,
  Sparkles,
  FolderOpen,
  ArrowRight,
  FileWarning,
  AlertTriangle,
  Eye,
} from "lucide-react";
import ProgressCharts from "../components/ProgressCharts";

export default function DashboardPage({
  user,
  progress,
  history,
  foldersData,
  practisedData,
  health,
  onStartPractice,
  onContinuePractice,
  onRetryIncorrect,
  onOpenPractisedReview,
  onOpenSettings,
  onOpenPdfManager,
  onViewResult,
}) {
  const hasPdfContent = (health?.extracted_chunks || 0) > 0;
  const canContinue = Boolean(progress?.last_practice_settings || progress?.active_attempt);
  const wrongUids = practisedData?.wrong_question_uids || [];
  const totalPractised = practisedData?.total_practised || 0;

  const [selectedType, setSelectedType] = React.useState("all");

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      className="space-y-6"
    >
      {/* Welcome Hero Card */}
      <section className="rounded-3xl bg-gradient-to-br from-navy-800 via-navy-800 to-navy-700 text-white p-6 sm:p-8 shadow-xl relative overflow-hidden">
        <div className="absolute -right-12 -top-12 w-48 h-48 rounded-full bg-skyaccent-400/10 blur-2xl pointer-events-none" />
        <div className="relative z-10 max-w-3xl">
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white/10 border border-white/15 text-xs font-medium text-skyaccent-100 mb-3">
            <Sparkles className="w-3.5 h-3.5 text-skyaccent-400" />
            <span>
              Allen's Keynotes • {health?.verified_questions || 0} Total Verbatim MCQs Extracted
            </span>
          </div>

          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">
            Welcome back, {user?.name || "Homeopathy Student"}
          </h1>
          <p className="text-slate-200 text-sm sm:text-base mt-2 leading-relaxed">
            Practice every possible unique MCQ directly from the lines of Allen's Keynotes — Direct Book Lines, Statement-wise, and Match the Column.
          </p>

          {!hasPdfContent && (
            <div className="mt-4 p-3.5 rounded-2xl bg-amber-500/20 border border-amber-300/30 flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2 text-xs sm:text-sm text-amber-100">
                <FileWarning className="w-4 h-4 text-amber-300 shrink-0" />
                <span>Upload or process Allen's Keynotes.pdf to extract MCQs.</span>
              </div>
              <button
                onClick={onOpenPdfManager}
                className="px-3 py-1.5 rounded-xl bg-amber-400 text-navy-900 text-xs font-bold hover:bg-amber-300 transition-colors"
              >
                Upload / Process PDF
              </button>
            </div>
          )}

          <div className="mt-6 flex flex-wrap items-center gap-3">
            <button
              onClick={() =>
                onStartPractice({
                  mode: "folder",
                  folder: "all",
                  questionType: selectedType,
                  difficulty: "mixed",
                  unlimited: false,
                  batchSize: 25,
                })
              }
              className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-skyaccent-500 hover:bg-skyaccent-400 text-white font-semibold text-sm shadow-lg shadow-skyaccent-500/25 transition-all active:scale-[0.98]"
            >
              <Play className="w-4 h-4 fill-current" />
              <span>Start Practising</span>
            </button>

            {canContinue && (
              <button
                onClick={onContinuePractice}
                className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-white/10 hover:bg-white/20 border border-white/20 text-white font-semibold text-sm transition-colors"
              >
                <RotateCcw className="w-4 h-4" />
                <span>Continue Practice</span>
              </button>
            )}

            {wrongUids.length > 0 && (
              <button
                onClick={() => onRetryIncorrect(wrongUids)}
                className="inline-flex items-center gap-2 px-4 py-3 rounded-xl bg-amber-500 hover:bg-amber-400 text-navy-950 font-bold text-sm shadow-md transition-colors"
              >
                <AlertTriangle className="w-4 h-4" />
                <span>Retry Wrong MCQs ({wrongUids.length})</span>
              </button>
            )}

            {totalPractised > 0 && (
              <button
                onClick={onOpenPractisedReview}
                className="inline-flex items-center gap-1.5 px-4 py-3 rounded-xl bg-white/10 hover:bg-white/20 border border-white/20 text-skyaccent-100 text-sm font-medium transition-colors"
              >
                <Eye className="w-4 h-4" />
                <span>Practised MCQs ({totalPractised})</span>
              </button>
            )}
          </div>
        </div>
      </section>

      {/* Core Stats Cards */}
      <section className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="bg-white rounded-2xl border border-slate-200/80 shadow-card p-5 flex items-center gap-4">
          <div className="w-12 h-12 rounded-2xl bg-navy-50 text-navy-800 flex items-center justify-center shrink-0">
            <HelpCircle className="w-6 h-6" />
          </div>
          <div>
            <p className="text-xs font-medium text-slate-500">Total Questions Attempted</p>
            <p className="text-2xl font-bold text-navy-800 mt-0.5">
              {progress?.total_attempted || 0}
            </p>
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200/80 shadow-card p-5 flex items-center gap-4">
          <div className="w-12 h-12 rounded-2xl bg-emerald-50 text-emerald-600 flex items-center justify-center shrink-0">
            <CheckCircle2 className="w-6 h-6" />
          </div>
          <div>
            <p className="text-xs font-medium text-slate-500">Total Correct Answers</p>
            <p className="text-2xl font-bold text-emerald-600 mt-0.5">
              {progress?.total_correct || 0}
            </p>
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200/80 shadow-card p-5 flex items-center gap-4">
          <div className="w-12 h-12 rounded-2xl bg-skyaccent-50 text-skyaccent-600 flex items-center justify-center shrink-0">
            <Target className="w-6 h-6" />
          </div>
          <div>
            <p className="text-xs font-medium text-slate-500">Overall Accuracy</p>
            <p className="text-2xl font-bold text-skyaccent-600 mt-0.5">
              {progress?.overall_accuracy || 0}%
            </p>
          </div>
        </div>
      </section>

      {/* Practice Scope — Exactly the 9 requested sections */}
      <section className="bg-white rounded-2xl border border-slate-200/80 shadow-card p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div className="flex items-center gap-2">
            <FolderOpen className="w-5 h-5 text-navy-800" />
            <div>
              <h2 className="text-base sm:text-lg font-bold text-navy-800">
                Practice Scope (Allen's Keynotes Topics)
              </h2>
              <p className="text-xs text-slate-500">
                Tap any section to practice all available unique MCQs for that topic
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-1.5 bg-slate-100 p-1 rounded-xl">
            {[
              { id: "all", label: "All Formats" },
              { id: "direct_line", label: "Book Line" },
              { id: "statement_wise", label: "Statement-wise" },
              { id: "match_column", label: "Match Column" },
            ].map((fmt) => (
              <button
                key={fmt.id}
                onClick={() => setSelectedType(fmt.id)}
                className={`px-3 py-1 rounded-lg text-xs font-semibold transition-colors ${
                  selectedType === fmt.id
                    ? "bg-navy-800 text-white shadow-xs"
                    : "text-slate-600 hover:text-navy-800"
                }`}
              >
                {fmt.label}
              </button>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {(foldersData?.folders || []).map((folder) => (
            <button
              key={folder.id}
              onClick={() =>
                onStartPractice({
                  mode: "folder",
                  folder: folder.id,
                  category: "all",
                  questionType: selectedType,
                  difficulty: "mixed",
                  unlimited: false,
                  batchSize: 25,
                })
              }
              className="text-left p-4 rounded-xl border border-slate-200 hover:border-skyaccent-400 hover:bg-skyaccent-50/50 transition-all group"
            >
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <FolderOpen className="w-4 h-4 text-skyaccent-600 shrink-0" />
                  <span className="font-semibold text-sm text-navy-800 group-hover:text-skyaccent-600 transition-colors">
                    {folder.name}
                  </span>
                </div>
                <ArrowRight className="w-4 h-4 text-slate-400 group-hover:text-skyaccent-500 transition-transform group-hover:translate-x-0.5" />
              </div>
              <p className="text-[11px] text-slate-500 mt-1 line-clamp-1">
                {folder.description}
              </p>
              <p className="text-xs font-semibold text-navy-700 mt-1.5">
                {folder.available_questions} Unique MCQs Available
              </p>
            </button>
          ))}
        </div>

        <div className="mt-4 pt-3 border-t border-slate-100 flex justify-end">
          <button
            onClick={onOpenSettings}
            className="text-xs font-semibold text-skyaccent-700 hover:text-navy-800 inline-flex items-center gap-1"
          >
            <span>Open Full Topic & Format Settings</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>
      </section>

      {/* Your Learning Progress Charts */}
      <ProgressCharts progress={progress} />

      {/* Recent Practice History */}
      <section className="bg-white rounded-2xl border border-slate-200/80 shadow-card p-5">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-base sm:text-lg font-bold text-navy-800">
            Recent Practice History
          </h2>
          {totalPractised > 0 && (
            <button
              onClick={onOpenPractisedReview}
              className="text-xs font-bold text-skyaccent-600 hover:text-navy-800"
            >
              Review All Practised ({totalPractised}) →
            </button>
          )}
        </div>

        {!history?.attempts?.length ? (
          <p className="text-sm text-slate-500 py-4 text-center">
            No practice sessions recorded yet. Select a topic above to begin!
          </p>
        ) : (
          <div className="divide-y divide-slate-100">
            {history.attempts.slice(0, 5).map((att) => {
              const summary = att.summary;
              const isSubmitted = att.status === "submitted";
              return (
                <div
                  key={att.attempt_id}
                  className="py-3 flex flex-wrap items-center justify-between gap-3"
                >
                  <div>
                    <div className="text-sm font-semibold text-navy-800 capitalize">
                      {att.settings?.folder && att.settings.folder !== "all"
                        ? att.settings.folder
                        : att.settings?.mode || "All Topics"}
                    </div>
                    <div className="text-xs text-slate-500 mt-0.5">
                      {new Date(att.started_at).toLocaleString()} •{" "}
                      {isSubmitted
                        ? `${summary?.correct_count || 0}/${summary?.total_questions || 0} Correct (${summary?.accuracy_percentage || 0}%)`
                        : `${Object.keys(att.answers || {}).length} answered (In Progress)`}
                    </div>
                  </div>
                  {isSubmitted ? (
                    <button
                      onClick={() => onViewResult(att.attempt_id)}
                      className="px-3 py-1.5 rounded-lg bg-navy-50 hover:bg-navy-100 text-navy-800 text-xs font-semibold transition-colors"
                    >
                      View Report
                    </button>
                  ) : (
                    <button
                      onClick={onContinuePractice}
                      className="px-3 py-1.5 rounded-lg bg-skyaccent-100 hover:bg-skyaccent-200 text-navy-800 text-xs font-semibold transition-colors"
                    >
                      Resume
                    </button>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </section>
    </motion.div>
  );
}
