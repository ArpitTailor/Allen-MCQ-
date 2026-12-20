import React, { useEffect, useRef, useState } from "react";
import { motion } from "framer-motion";
import {
  ChevronLeft,
  ChevronRight,
  Loader2,
  Send,
  Sparkles,
  WifiOff,
  FileUp,
  CheckCircle2,
} from "lucide-react";
import QuestionCard from "../components/QuestionCard";
import { api, getOfflineCachedQuestions } from "../services/api";

export default function PracticePage({
  settings,
  attemptId,
  setAttemptId,
  questions,
  setQuestions,
  answers,
  setAnswers,
  onRequestSubmitTest,
  onOpenPdfManager,
}) {
  const [currentIndex, setCurrentIndex] = useState(0);
  const [loadingBatch, setLoadingBatch] = useState(false);
  const [totalAvailable, setTotalAvailable] = useState(0);
  const [exhausted, setExhausted] = useState(false);
  const [needsPdf, setNeedsPdf] = useState(false);
  const [offlineMode, setOfflineMode] = useState(false);
  const [error, setError] = useState("");
  const cardRefs = useRef({});
  const autoScrollTimer = useRef(null);
  const fetchingNextRef = useRef(false);

  const loadBatch = async (isInitial = false) => {
    if (fetchingNextRef.current || (!isInitial && exhausted)) return;
    fetchingNextRef.current = true;
    setLoadingBatch(true);
    setError("");

    try {
      const excludeUids = isInitial ? [] : questions.map((q) => q.question_uid);
      const batchSize = settings?.batchSize || 25;
      const data = await api.getQuestions({
        mode: settings?.mode || "folder",
        category: settings?.category || "all",
        folder: settings?.folder || "all",
        question_type: settings?.questionType || "all",
        chapter: settings?.chapter || "all",
        remedy: settings?.remedy || "all",
        difficulty: settings?.difficulty || "mixed",
        batch_size: batchSize,
        unlimited: false,
        attempt_id: isInitial ? "" : attemptId,
        exclude_uids: excludeUids.join(","),
        retry_uids: settings?.retryUids?.join(",") || "",
      });

      if (data.needs_pdf) {
        setNeedsPdf(true);
        return;
      }

      setNeedsPdf(false);
      setOfflineMode(false);
      if (data.attempt_id) {
        setAttemptId(data.attempt_id);
      }
      if (typeof data.total_available === "number") {
        setTotalAvailable(data.total_available);
      }

      const incoming = data.questions || [];
      if (isInitial) {
        setQuestions(incoming);
        setCurrentIndex(0);
        setExhausted(incoming.length < batchSize || (data.total_available && incoming.length >= data.total_available));
      } else {
        const seen = new Set(questions.map((q) => q.question_uid));
        const fresh = incoming.filter((q) => !seen.has(q.question_uid));
        if (fresh.length === 0 || incoming.length < batchSize) {
          setExhausted(true);
        }
        if (fresh.length > 0) {
          setQuestions((prev) => [...prev, ...fresh]);
        }
      }
    } catch (err) {
      const cached = getOfflineCachedQuestions();
      if (isInitial && cached.length > 0 && !navigator.onLine) {
        setOfflineMode(true);
        setQuestions(cached.slice(0, 25));
      } else {
        setError(err.message || "Could not load MCQs.");
      }
    } finally {
      setLoadingBatch(false);
      fetchingNextRef.current = false;
    }
  };

  useEffect(() => {
    if (questions.length === 0) {
      setExhausted(false);
      loadBatch(true);
    }
    return () => {
      if (autoScrollTimer.current) clearTimeout(autoScrollTimer.current);
    };
  }, [settings]);

  const scrollToQuestion = (idx) => {
    if (idx < 0 || idx >= questions.length) return;
    setCurrentIndex(idx);
    const uid = questions[idx]?.question_uid;
    const el = cardRefs.current[uid];
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  };

  const handleSelectAnswer = async (questionUid, selectedOption) => {
    if (answers[questionUid]?.locked) return;

    try {
      const res = await api.submitAnswer({
        attempt_id: attemptId,
        question_uid: questionUid,
        selected_option: selectedOption,
      });

      if (res.attempt_id && !attemptId) {
        setAttemptId(res.attempt_id);
      }

      setAnswers((prev) => ({
        ...prev,
        [questionUid]: {
          locked: true,
          selected_option: selectedOption,
          correct_option: res.correct_option,
          is_correct: res.is_correct,
          explanation: res.explanation,
          evidence_quote: res.evidence_quote,
          remedy: res.remedy,
          page_number: res.page_number,
        },
      }));

      const idx = questions.findIndex((q) => q.question_uid === questionUid);

      // Load next batch of remaining unique questions in this topic when nearing end
      if (!exhausted && !settings?.retryUids?.length && idx >= questions.length - 3) {
        loadBatch(false);
      }

      if (idx >= 0 && idx + 1 < questions.length) {
        if (autoScrollTimer.current) clearTimeout(autoScrollTimer.current);
        autoScrollTimer.current = setTimeout(() => {
          scrollToQuestion(idx + 1);
        }, 1100);
      }
    } catch (err) {
      setError(err.message || "Failed to verify answer.");
    }
  };

  const attemptedCount = Object.keys(answers).length;
  const correctCount = Object.values(answers).filter((a) => a.is_correct).length;
  const denominator = Math.max(1, questions.length);
  const progressPct = Math.round((attemptedCount / denominator) * 100);

  if (needsPdf) {
    return (
      <div className="bg-white rounded-3xl border border-slate-200 shadow-card p-8 text-center max-w-xl mx-auto">
        <FileUp className="w-12 h-12 text-skyaccent-500 mx-auto mb-3" />
        <h2 className="text-xl font-bold text-navy-800">
          Allen's Keynotes PDF Required
        </h2>
        <p className="text-sm text-slate-600 mt-2">
          Upload or process <strong>Allen's Keynotes.pdf</strong> to unlock practice.
        </p>
        <button
          onClick={onOpenPdfManager}
          className="mt-5 px-5 py-2.5 rounded-xl bg-navy-800 hover:bg-navy-700 text-white text-sm font-semibold"
        >
          Go to PDF Source Manager
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-5">
      {/* Sticky Examination Progress Bar */}
      <div className="sticky top-16 z-20 bg-slate-50/95 backdrop-blur-md py-3 border-b border-slate-200/80 -mx-4 px-4">
        <div className="max-w-5xl mx-auto flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <span className="text-xs sm:text-sm font-bold text-navy-800">
              Question {Math.min(currentIndex + 1, Math.max(1, questions.length))} of {questions.length}
              {totalAvailable > questions.length ? ` (${totalAvailable} total in topic)` : ""}
            </span>
            {offlineMode && (
              <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-amber-100 text-amber-800">
                <WifiOff className="w-3 h-3" />
                Offline Cache
              </span>
            )}
          </div>

          <div className="flex items-center gap-4 text-xs sm:text-sm">
            <span className="font-semibold text-emerald-700 bg-emerald-50 px-3 py-1 rounded-lg border border-emerald-200">
              Score: {correctCount} / {attemptedCount}
            </span>
            <div className="hidden sm:flex items-center gap-1.5">
              <button
                onClick={() => scrollToQuestion(currentIndex - 1)}
                disabled={currentIndex <= 0}
                className="p-1.5 rounded-lg border border-slate-200 bg-white disabled:opacity-40 hover:bg-slate-100"
                title="Previous Question"
              >
                <ChevronLeft className="w-4 h-4" />
              </button>
              <button
                onClick={() => scrollToQuestion(currentIndex + 1)}
                disabled={currentIndex >= questions.length - 1}
                className="p-1.5 rounded-lg border border-slate-200 bg-white disabled:opacity-40 hover:bg-slate-100"
                title="Next Question"
              >
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        </div>

        {/* Animated Progress Bar */}
        <div className="max-w-5xl mx-auto mt-2.5 w-full h-2 bg-slate-200 rounded-full overflow-hidden">
          <motion.div
            className="h-full bg-gradient-to-r from-navy-800 to-skyaccent-500 rounded-full"
            initial={{ width: 0 }}
            animate={{ width: `${progressPct}%` }}
            transition={{ duration: 0.35 }}
          />
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-red-50 border border-red-200 text-red-700 text-sm">
          {error}
        </div>
      )}

      {!loadingBatch && questions.length === 0 && (
        <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center space-y-3">
          <CheckCircle2 className="w-10 h-10 text-emerald-600 mx-auto" />
          <h3 className="text-lg font-bold text-navy-800">
            All Unique MCQs Already Practised in This Scope!
          </h3>
          <p className="text-sm text-slate-500">
            You have completed every available MCQ in this selection. You can review your practised questions or retry wrong ones from Home/History.
          </p>
        </div>
      )}

      {/* Questions Feed */}
      <div className="space-y-5">
        {questions.map((q, idx) => (
          <QuestionCard
            key={q.question_uid}
            question={q}
            index={idx}
            answerState={answers[q.question_uid]}
            onSelectAnswer={handleSelectAnswer}
            cardRef={(el) => {
              if (el) cardRefs.current[q.question_uid] = el;
            }}
          />
        ))}
      </div>

      {/* Loading Skeleton while loading remaining unique questions */}
      {loadingBatch && (
        <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-4 animate-pulse">
          <div className="flex items-center gap-2 text-sm font-semibold text-navy-700">
            <Loader2 className="w-4 h-4 animate-spin text-skyaccent-500" />
            <span>Loading unique MCQs from Allen's Keynotes...</span>
          </div>
          <div className="h-5 bg-slate-200 rounded w-3/4" />
          <div className="space-y-2.5">
            <div className="h-11 bg-slate-100 rounded-xl" />
            <div className="h-11 bg-slate-100 rounded-xl" />
          </div>
        </div>
      )}

      {/* Bottom Controls */}
      {questions.length > 0 && (
        <div className="bg-white rounded-2xl border border-slate-200 shadow-card p-4 sm:p-5 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => scrollToQuestion(currentIndex - 1)}
              disabled={currentIndex <= 0}
              className="inline-flex items-center gap-1 px-3.5 py-2 rounded-xl border border-slate-200 text-xs sm:text-sm font-semibold text-slate-700 disabled:opacity-40 hover:bg-slate-50"
            >
              <ChevronLeft className="w-4 h-4" />
              Previous
            </button>
            <button
              type="button"
              onClick={() => scrollToQuestion(currentIndex + 1)}
              disabled={currentIndex >= questions.length - 1}
              className="inline-flex items-center gap-1 px-3.5 py-2 rounded-xl border border-slate-200 text-xs sm:text-sm font-semibold text-slate-700 disabled:opacity-40 hover:bg-slate-50"
            >
              Next
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            {!exhausted && !settings?.retryUids?.length && (
              <button
                type="button"
                disabled={loadingBatch}
                onClick={() => loadBatch(false)}
                className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-skyaccent-100 hover:bg-skyaccent-200 text-navy-800 text-xs sm:text-sm font-bold transition-colors"
              >
                <Sparkles className="w-4 h-4 text-skyaccent-600" />
                <span>Load More MCQs</span>
              </button>
            )}

            <button
              type="button"
              onClick={onRequestSubmitTest}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-navy-800 hover:bg-navy-700 text-white text-sm font-bold shadow-md transition-colors"
            >
              <Send className="w-4 h-4" />
              <span>Submit Test</span>
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
