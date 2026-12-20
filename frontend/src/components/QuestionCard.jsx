import React, { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  CheckCircle2,
  XCircle,
  BookOpen,
  ChevronDown,
  ChevronUp,
  Lock,
  Loader2,
} from "lucide-react";
import { api } from "../services/api";

const LETTERS = ["A", "B", "C", "D"];

export default function QuestionCard({
  question,
  index,
  answerState,
  onSelectAnswer,
  cardRef,
}) {
  const [showExplanation, setShowExplanation] = useState(false);
  const [explanationData, setExplanationData] = useState(null);
  const [loadingExp, setLoadingExp] = useState(false);
  const [expError, setExpError] = useState("");

  const isLocked = Boolean(answerState?.locked);
  const selected = answerState?.selected_option || null;
  const correct = answerState?.correct_option || explanationData?.correct_option || null;
  const isCorrect = answerState?.is_correct;

  const resolvedExplanation =
    answerState?.explanation || explanationData?.explanation || "";
  const resolvedRemedy =
    answerState?.remedy || explanationData?.remedy || question.remedy;
  const resolvedPage =
    answerState?.page_number || explanationData?.page_number || question.page_number;
  const resolvedQuote =
    answerState?.evidence_quote || explanationData?.evidence_quote || "";

  const structured = question.structured_data;

  const handleToggleExplanation = async () => {
    const nextOpen = !showExplanation;
    setShowExplanation(nextOpen);

    if (nextOpen && !resolvedExplanation && !loadingExp) {
      setLoadingExp(true);
      setExpError("");
      try {
        const res = await api.getExplanation(question.question_uid);
        setExplanationData(res);
      } catch (err) {
        setExpError(err.message || "Could not load explanation.");
      } finally {
        setLoadingExp(false);
      }
    }
  };

  return (
    <motion.article
      ref={cardRef}
      initial={{ opacity: 0, y: 14 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      className="bg-white rounded-2xl border border-slate-200 shadow-card p-5 sm:p-6 scroll-mt-24"
    >
      {/* Question Header: only Question number + difficulty (no topic/page giveaway) */}
      <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
        <div className="flex items-center gap-2">
          <span className="inline-flex items-center px-3 py-1 rounded-full text-xs font-bold bg-navy-800 text-white">
            Question {index + 1}
          </span>
          <span
            className={`inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium capitalize ${
              question.difficulty === "hard"
                ? "bg-rose-50 text-rose-700"
                : question.difficulty === "easy"
                ? "bg-emerald-50 text-emerald-700"
                : "bg-amber-50 text-amber-700"
            }`}
          >
            {question.difficulty}
          </span>
        </div>

        {isLocked && (
          <span className="inline-flex items-center gap-1 text-xs font-medium text-slate-400">
            <Lock className="w-3.5 h-3.5" />
            Locked
          </span>
        )}
      </div>

      {/* Question Body: Pure exact lines from Allen's Keynotes */}
      {structured?.format === "match_column" ? (
        <div className="mb-5 grid grid-cols-1 md:grid-cols-2 gap-3 text-sm">
          <div className="rounded-xl bg-slate-50 border border-slate-200 p-3.5 space-y-2">
            {(structured.left || []).map((row) => (
              <div key={row.key} className="flex gap-2 text-slate-900 leading-snug">
                <span className="font-bold text-navy-800 shrink-0">{row.key}.</span>
                <span>{row.text}</span>
              </div>
            ))}
          </div>
          <div className="rounded-xl bg-skyaccent-50/50 border border-skyaccent-200 p-3.5 space-y-2">
            {(structured.right || []).map((row) => (
              <div key={row.key} className="flex gap-2 text-navy-900 font-semibold">
                <span className="font-bold text-skyaccent-700 shrink-0">{row.key}.</span>
                <span>{row.text}</span>
              </div>
            ))}
          </div>
        </div>
      ) : structured?.format === "statement_wise" ? (
        <div className="mb-5 space-y-2.5">
          {(structured.statements || []).map((stmt, idx) => (
            <div
              key={idx}
              className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 text-slate-900 text-sm sm:text-base font-medium leading-relaxed"
            >
              <span className="font-bold text-navy-800 mr-2">
                Statement {idx === 0 ? "I" : "II"}:
              </span>
              {stmt}
            </div>
          ))}
        </div>
      ) : (
        <h3 className="text-base sm:text-lg font-semibold text-slate-900 leading-relaxed mb-5 whitespace-pre-line">
          {question.question}
        </h3>
      )}

      {/* Options A, B, C, D */}
      <div className="space-y-2.5">
        {LETTERS.map((letter) => {
          const text = question.options?.[letter] || "";
          const isSelectedOption = selected === letter;
          const isCorrectOption = isLocked && correct === letter;
          const isWrongSelected = isLocked && isSelectedOption && !isCorrect;

          let containerClass =
            "border-slate-200 bg-slate-50/60 hover:bg-skyaccent-50 hover:border-skyaccent-400 text-slate-800";
          let badgeClass = "bg-white border-slate-300 text-navy-800";

          if (isCorrectOption) {
            containerClass =
              "border-emerald-500 bg-emerald-50 text-emerald-950 ring-1 ring-emerald-500";
            badgeClass = "bg-emerald-600 border-emerald-600 text-white";
          } else if (isWrongSelected) {
            containerClass =
              "border-red-500 bg-red-50 text-red-950 ring-1 ring-red-500";
            badgeClass = "bg-red-600 border-red-600 text-white";
          } else if (isLocked) {
            containerClass = "border-slate-200 bg-slate-50/40 text-slate-500 opacity-80";
          }

          return (
            <button
              key={letter}
              type="button"
              disabled={isLocked}
              onClick={() => onSelectAnswer(question.question_uid, letter)}
              className={`w-full text-left flex items-center justify-between gap-3 p-3.5 sm:p-4 rounded-xl border transition-all duration-150 ${containerClass} ${
                isLocked ? "cursor-default" : "active:scale-[0.99] cursor-pointer"
              }`}
            >
              <div className="flex items-start gap-3">
                <span
                  className={`w-7 h-7 rounded-lg border font-bold text-xs flex items-center justify-center shrink-0 mt-0.5 ${badgeClass}`}
                >
                  {letter}
                </span>
                <span className="text-sm sm:text-base leading-snug font-medium">
                  {letter}. {text}
                </span>
              </div>

              <div className="shrink-0">
                {isCorrectOption && (
                  <CheckCircle2 className="w-5 h-5 text-emerald-600" />
                )}
                {isWrongSelected && (
                  <XCircle className="w-5 h-5 text-red-600" />
                )}
              </div>
            </button>
          );
        })}
      </div>

      {/* Instant Feedback Banner */}
      <AnimatePresence>
        {isLocked && (
          <motion.div
            initial={{ opacity: 0, y: -6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            className={`mt-4 px-4 py-3 rounded-xl flex flex-wrap items-center justify-between gap-2 text-sm font-semibold ${
              isCorrect
                ? "bg-emerald-100 text-emerald-900 border border-emerald-200"
                : "bg-red-100 text-red-900 border border-red-200"
            }`}
          >
            <div className="flex items-center gap-2">
              {isCorrect ? (
                <>
                  <CheckCircle2 className="w-5 h-5 text-emerald-600 shrink-0" />
                  <span>Correct Answer!</span>
                </>
              ) : (
                <>
                  <XCircle className="w-5 h-5 text-red-600 shrink-0" />
                  <span>
                    Incorrect Answer! Correct option: <strong>{correct}</strong>
                  </span>
                </>
              )}
            </div>
            <span className="text-xs font-medium opacity-85">
              {resolvedRemedy} • PDF Page {resolvedPage}
            </span>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Show Explanation Button */}
      <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between gap-2">
        <button
          type="button"
          onClick={handleToggleExplanation}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs sm:text-sm font-semibold bg-navy-50 hover:bg-navy-100 text-navy-800 border border-navy-200/70 transition-colors"
        >
          <BookOpen className="w-4 h-4 text-skyaccent-600" />
          <span>{showExplanation ? "Hide Explanation" : "Show Explanation"}</span>
          {showExplanation ? (
            <ChevronUp className="w-4 h-4" />
          ) : (
            <ChevronDown className="w-4 h-4" />
          )}
        </button>
      </div>

      {/* Expandable Explanation Panel */}
      <AnimatePresence initial={false}>
        {showExplanation && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.25, ease: "easeInOut" }}
            className="overflow-hidden"
          >
            <div className="mt-3 p-4 rounded-xl bg-skyaccent-50/70 border border-skyaccent-200 text-sm text-slate-700 space-y-2.5">
              {loadingExp ? (
                <div className="flex items-center gap-2 text-navy-700">
                  <Loader2 className="w-4 h-4 animate-spin" />
                  <span>Loading textbook explanation...</span>
                </div>
              ) : expError ? (
                <p className="text-red-600 text-xs">{expError}</p>
              ) : (
                <>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-bold text-navy-800">
                      Medicine: {resolvedRemedy}
                    </span>
                    <span className="text-xs font-semibold px-2 py-0.5 rounded-md bg-white text-navy-700 border border-skyaccent-200">
                      Correct Answer: {correct} • PDF Page {resolvedPage}
                    </span>
                  </div>
                  <p className="leading-relaxed text-slate-800">
                    {resolvedExplanation}
                  </p>
                  {resolvedQuote && (
                    <blockquote className="text-xs italic text-slate-700 border-l-2 border-skyaccent-500 pl-3 py-0.5">
                      As-It-Is Book Line: "{resolvedQuote}"
                    </blockquote>
                  )}
                </>
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.article>
  );
}
