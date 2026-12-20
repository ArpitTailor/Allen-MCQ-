import React, { useState } from "react";
import { motion } from "framer-motion";
import { FolderOpen, Layers, Play, Sliders, Sparkles } from "lucide-react";

export default function SettingsPage({ foldersData, initialSettings, onStartPractice }) {
  const folders = foldersData?.folders || [];
  const [selectedFolder, setSelectedFolder] = useState(
    initialSettings?.folder || (folders[0]?.id || "Mind")
  );
  const [questionType, setQuestionType] = useState(initialSettings?.questionType || "all");
  const [difficulty, setDifficulty] = useState(initialSettings?.difficulty || "mixed");
  const [batchSize, setBatchSize] = useState(initialSettings?.batchSize || 25);

  const selectedFolderObj = folders.find((f) => f.id === selectedFolder);
  const totalAvailableForChoice =
    selectedFolder === "all"
      ? folders.reduce((sum, f) => sum + (f.available_questions || 0), 0)
      : selectedFolderObj?.available_questions || 0;

  const handleStart = (e) => {
    e.preventDefault();
    onStartPractice({
      mode: "folder",
      folder: selectedFolder,
      category: "all",
      chapter: "all",
      remedy: "all",
      questionType,
      difficulty,
      unlimited: false,
      batchSize,
    });
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      className="max-w-3xl mx-auto"
    >
      <form
        onSubmit={handleStart}
        className="bg-white rounded-3xl border border-slate-200 shadow-card p-6 sm:p-8 space-y-6"
      >
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-2xl bg-navy-50 text-navy-800 flex items-center justify-center">
            <Sliders className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-navy-800">Practice Scope & Formats</h1>
            <p className="text-xs text-slate-500">
              Maximum possible verbatim MCQs directly from Allen's Keynotes
            </p>
          </div>
        </div>

        {/* Practice Scope: Strictly the 9 requested topics */}
        <div>
          <div className="flex items-center justify-between mb-2.5">
            <label className="text-sm font-bold text-navy-800 flex items-center gap-1.5">
              <FolderOpen className="w-4 h-4 text-skyaccent-600" />
              <span>Practice Scope (Select Section)</span>
            </label>
            <button
              type="button"
              onClick={() => setSelectedFolder("all")}
              className={`text-xs font-semibold px-2.5 py-1 rounded-lg border transition-colors ${
                selectedFolder === "all"
                  ? "bg-navy-800 text-white border-navy-800"
                  : "bg-slate-50 text-slate-600 border-slate-200 hover:border-skyaccent-400"
              }`}
            >
              All 9 Topics Combined
            </button>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
            {folders.map((f) => (
              <button
                key={f.id}
                type="button"
                onClick={() => setSelectedFolder(f.id)}
                className={`text-left p-3.5 rounded-xl border transition-all ${
                  selectedFolder === f.id
                    ? "border-navy-800 bg-navy-50 ring-1 ring-navy-800"
                    : "border-slate-200 hover:border-skyaccent-400"
                }`}
              >
                <div className="font-semibold text-sm text-navy-800">{f.name}</div>
                <div className="text-[11px] text-slate-500 mt-0.5 line-clamp-1">
                  {f.description}
                </div>
                <div className="text-xs font-bold text-skyaccent-700 mt-1.5">
                  {f.available_questions} Max MCQs
                </div>
              </button>
            ))}
          </div>
        </div>

        {/* Question Format Selection */}
        <div>
          <label className="block text-sm font-bold text-navy-800 mb-2.5 flex items-center gap-1.5">
            <Layers className="w-4 h-4 text-skyaccent-600" />
            <span>MCQ Question Type</span>
          </label>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
            {[
              { id: "all", label: "All Formats", desc: "Direct + Statement + Match" },
              { id: "direct_line", label: "Book Line", desc: "Exact line → Medicine" },
              { id: "statement_wise", label: "Statement-wise", desc: "Statement I & II" },
              { id: "match_column", label: "Match Column", desc: "Column I vs Column II" },
            ].map((qt) => (
              <button
                key={qt.id}
                type="button"
                onClick={() => setQuestionType(qt.id)}
                className={`p-3 rounded-xl border text-left transition-all ${
                  questionType === qt.id
                    ? "bg-navy-800 text-white border-navy-800 shadow-xs"
                    : "bg-slate-50 text-slate-700 border-slate-200 hover:border-skyaccent-400"
                }`}
              >
                <div className="text-xs sm:text-sm font-bold">{qt.label}</div>
                <div
                  className={`text-[11px] mt-0.5 ${
                    questionType === qt.id ? "text-skyaccent-200" : "text-slate-500"
                  }`}
                >
                  {qt.desc}
                </div>
              </button>
            ))}
          </div>
        </div>

        {/* Difficulty Selection */}
        <div>
          <label className="block text-sm font-bold text-navy-800 mb-2.5">
            Difficulty Level
          </label>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
            {[
              { id: "mixed", label: "All / Mixed" },
              { id: "easy", label: "Easy" },
              { id: "medium", label: "Medium" },
              { id: "hard", label: "Hard" },
            ].map((d) => (
              <button
                key={d.id}
                type="button"
                onClick={() => setDifficulty(d.id)}
                className={`py-2.5 px-3 rounded-xl border text-sm font-semibold transition-all ${
                  difficulty === d.id
                    ? "bg-navy-800 text-white border-navy-800 shadow-xs"
                    : "bg-slate-50 text-slate-700 border-slate-200 hover:border-skyaccent-400"
                }`}
              >
                {d.label}
              </button>
            ))}
          </div>
        </div>

        {/* Questions Per Batch */}
        <div>
          <label className="block text-sm font-bold text-navy-800 mb-1.5">
            Questions Per Page Batch
          </label>
          <div className="flex flex-wrap items-center gap-2">
            {[15, 25, 50, 100].map((sz) => (
              <button
                key={sz}
                type="button"
                onClick={() => setBatchSize(sz)}
                className={`px-4 py-2 rounded-xl text-xs font-bold border ${
                  batchSize === sz
                    ? "bg-skyaccent-500 text-white border-skyaccent-500"
                    : "bg-white text-slate-600 border-slate-200"
                }`}
              >
                {sz === 100 ? "Up to 100 / batch" : `${sz} MCQs`}
              </button>
            ))}
          </div>
        </div>

        <button
          type="submit"
          className="w-full py-3.5 rounded-2xl bg-navy-800 hover:bg-navy-700 text-white font-bold text-base shadow-lg flex items-center justify-center gap-2 transition-all active:scale-[0.99]"
        >
          <Play className="w-5 h-5 fill-current" />
          <span>
            Start Practice ({totalAvailableForChoice > 0 ? `${totalAvailableForChoice} MCQs Available` : "Start"})
          </span>
          <Sparkles className="w-4 h-4 text-skyaccent-400" />
        </button>
      </form>
    </motion.div>
  );
}
