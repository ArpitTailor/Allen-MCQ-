import React, { useEffect, useState } from "react";
import { AnimatePresence } from "framer-motion";
import SplashScreen from "./components/SplashScreen";
import TopHeader from "./components/TopHeader";
import BottomNav from "./components/BottomNav";
import ConfirmModal from "./components/ConfirmModal";
import AuthModal from "./components/AuthModal";
import DashboardPage from "./pages/DashboardPage";
import SettingsPage from "./pages/SettingsPage";
import PracticePage from "./pages/PracticePage";
import ResultPage from "./pages/ResultPage";
import HistoryPage from "./pages/HistoryPage";
import PdfManagerPage from "./pages/PdfManagerPage";
import { api } from "./services/api";
import { usePWAInstall } from "./hooks/usePWAInstall";

export default function App() {
  const [showSplash, setShowSplash] = useState(true);
  const [activeTab, setActiveTab] = useState("dashboard");
  const [user, setUser] = useState(null);
  const [health, setHealth] = useState(null);
  const [topics, setTopics] = useState(null);
  const [foldersData, setFoldersData] = useState(null);
  const [chaptersData, setChaptersData] = useState(null);
  const [progress, setProgress] = useState(null);
  const [history, setHistory] = useState(null);
  const [practisedData, setPractisedData] = useState(null);

  // Active Practice Session state
  const [practiceSettings, setPracticeSettings] = useState({
    mode: "folder",
    category: "all",
    folder: "Mind",
    questionType: "all",
    chapter: "all",
    remedy: "all",
    difficulty: "mixed",
    unlimited: false,
    batchSize: 25,
  });
  const [attemptId, setAttemptId] = useState("");
  const [questions, setQuestions] = useState([]);
  const [answers, setAnswers] = useState({});
  const [currentResult, setCurrentResult] = useState(null);

  const [confirmSubmitOpen, setConfirmSubmitOpen] = useState(false);
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [iosTipOpen, setIosTipOpen] = useState(false);

  const pwa = usePWAInstall();

  const refreshDashboardData = async () => {
    try {
      const [h, t, f, c, p, hist, prac] = await Promise.all([
        api.health().catch(() => null),
        api.getTopics().catch(() => null),
        api.getFolders().catch(() => null),
        api.getChapters().catch(() => null),
        api.getProgress().catch(() => null),
        api.getHistory().catch(() => null),
        api.getPractised({ limit: 300 }).catch(() => null),
      ]);
      if (h) setHealth(h);
      if (t) setTopics(t);
      if (f) setFoldersData(f);
      if (c) setChaptersData(c);
      if (p) setProgress(p);
      if (hist) setHistory(hist);
      if (prac) setPractisedData(prac);
    } catch {
      // handled gracefully per-call
    }
  };

  useEffect(() => {
    const boot = async () => {
      try {
        const guest = await api.ensureGuestSession();
        setUser(guest.user);
      } catch {
        // offline boot fallback
      }
      await refreshDashboardData();
      setTimeout(() => setShowSplash(false), 650);
    };
    boot();
  }, []);

  const startNewPractice = (newSettings) => {
    setPracticeSettings(newSettings);
    setAttemptId("");
    setQuestions([]);
    setAnswers({});
    setActiveTab("practice");
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const handleContinuePractice = () => {
    if (questions.length > 0 && attemptId) {
      setActiveTab("practice");
      return;
    }
    const last = progress?.last_practice_settings || {
      mode: "unlimited",
      category: "all",
      difficulty: "mixed",
      unlimited: true,
    };
    startNewPractice(last);
  };

  const handleConfirmSubmitTest = async () => {
    setConfirmSubmitOpen(false);
    if (!attemptId) return;
    try {
      const res = await api.submitTest({
        attempt_id: attemptId,
        question_uids: questions.map((q) => q.question_uid),
      });
      setCurrentResult(res);
      setAttemptId("");
      setQuestions([]);
      setAnswers({});
      setActiveTab("result");
      await refreshDashboardData();
    } catch (err) {
      alert(err.message || "Could not submit test.");
    }
  };

  const handleViewResult = async (targetAttemptId) => {
    try {
      const res = await api.getResults(targetAttemptId);
      setCurrentResult({
        attempt_id: targetAttemptId,
        submitted_at: res.attempt?.submitted_at,
        summary: res.summary,
        review_items: res.review_items,
      });
      setActiveTab("result");
    } catch (err) {
      alert(err.message || "Could not load test result.");
    }
  };

  const handleRetryIncorrect = (incorrectUids) => {
    startNewPractice({
      mode: "retry",
      category: "all",
      difficulty: "mixed",
      unlimited: false,
      retryUids: incorrectUids,
      batchSize: incorrectUids.length,
    });
  };

  const handleInstallClick = async () => {
    if (pwa.canInstall) {
      await pwa.promptInstall();
    } else if (pwa.isIOS) {
      setIosTipOpen(true);
    }
  };

  const answeredCount = Object.keys(answers).length;
  const unansweredCount = Math.max(0, questions.length - answeredCount);

  return (
    <div className="min-h-screen flex flex-col bg-slate-50">
      <AnimatePresence>{showSplash && <SplashScreen />}</AnimatePresence>

      <TopHeader
        activeTab={activeTab}
        onNavigate={setActiveTab}
        user={user}
        onOpenAuth={() => setAuthModalOpen(true)}
        canInstall={pwa.canInstall}
        isInstalled={pwa.isInstalled}
        isIOS={pwa.isIOS}
        onInstallClick={handleInstallClick}
        hasActiveTest={questions.length > 0}
        onRequestSubmitTest={() => setConfirmSubmitOpen(true)}
      />

      {iosTipOpen && (
        <div className="bg-skyaccent-100 border-b border-skyaccent-200 px-4 py-2.5 text-xs text-navy-800 flex items-center justify-between gap-2">
          <span>
            To install on iPhone/iPad: tap <strong>Share</strong> in Safari, then choose{" "}
            <strong>Add to Home Screen</strong>.
          </span>
          <button
            onClick={() => setIosTipOpen(false)}
            className="font-bold underline shrink-0"
          >
            Dismiss
          </button>
        </div>
      )}

      <main className="flex-1 max-w-5xl w-full mx-auto px-4 py-6 safe-pb">
        {activeTab === "dashboard" && (
          <DashboardPage
            user={user}
            progress={progress}
            history={history}
            foldersData={foldersData}
            practisedData={practisedData}
            health={health}
            onStartPractice={startNewPractice}
            onContinuePractice={handleContinuePractice}
            onRetryIncorrect={handleRetryIncorrect}
            onOpenPractisedReview={() => {
              refreshDashboardData();
              setActiveTab("history");
            }}
            onOpenSettings={() => setActiveTab("settings")}
            onOpenPdfManager={() => setActiveTab("pdf")}
            onViewResult={handleViewResult}
          />
        )}

        {activeTab === "settings" && (
          <SettingsPage
            foldersData={foldersData}
            initialSettings={practiceSettings}
            onStartPractice={startNewPractice}
          />
        )}

        {activeTab === "practice" && (
          <PracticePage
            settings={practiceSettings}
            attemptId={attemptId}
            setAttemptId={setAttemptId}
            questions={questions}
            setQuestions={setQuestions}
            answers={answers}
            setAnswers={setAnswers}
            onRequestSubmitTest={() => setConfirmSubmitOpen(true)}
            onOpenPdfManager={() => setActiveTab("pdf")}
          />
        )}

        {activeTab === "result" && (
          <ResultPage
            result={currentResult}
            onRetryIncorrect={handleRetryIncorrect}
            onStartNewTest={() => setActiveTab("settings")}
          />
        )}

        {activeTab === "history" && (
          <HistoryPage
            history={history}
            practisedData={practisedData}
            foldersData={foldersData}
            onViewResult={handleViewResult}
            onResumePractice={handleContinuePractice}
            onRetryIncorrect={handleRetryIncorrect}
          />
        )}

        {activeTab === "pdf" && (
          <PdfManagerPage
            health={health}
            topics={topics}
            onRefreshAll={refreshDashboardData}
          />
        )}
      </main>

      <BottomNav activeTab={activeTab} onNavigate={setActiveTab} />

      <ConfirmModal
        open={confirmSubmitOpen}
        title="Submit Practice Test?"
        message={`You have answered ${answeredCount} out of ${questions.length} loaded questions (${unansweredCount} unanswered). Are you sure you want to finish and view your performance report?`}
        confirmLabel="Yes, Submit Test"
        onConfirm={handleConfirmSubmitTest}
        onCancel={() => setConfirmSubmitOpen(false)}
      />

      <AuthModal
        open={authModalOpen}
        onClose={() => setAuthModalOpen(false)}
        user={user}
        onAuthSuccess={(newUser) => {
          setUser(newUser);
          refreshDashboardData();
        }}
      />
    </div>
  );
}

