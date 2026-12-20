import React, { useEffect, useState } from "react";
import { motion } from "framer-motion";
import {
  FileUp,
  Cpu,
  CheckCircle2,
  Loader2,
  ShieldCheck,
  Database,
  RefreshCw,
} from "lucide-react";
import { api } from "../services/api";

export default function PdfManagerPage({ health, topics, onRefreshAll }) {
  const [statusData, setStatusData] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [processing, setProcessing] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const fetchStatus = async () => {
    try {
      const data = await api.pdfStatus();
      setStatusData(data);
      const latest = data.latest_document;
      if (latest?.status === "processing") {
        setProcessing(true);
      } else {
        setProcessing(false);
      }
    } catch (err) {
      setError(err.message);
    }
  };

  useEffect(() => {
    fetchStatus();
  }, []);

  useEffect(() => {
    if (!processing) return undefined;
    const timer = setInterval(async () => {
      await fetchStatus();
      onRefreshAll();
    }, 2000);
    return () => clearInterval(timer);
  }, [processing]);

  const handleUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setError("");
    setMessage("");
    try {
      const res = await api.uploadPdf(file, true);
      setMessage(`Uploaded "${res.document.filename}" (${res.document.total_pages} pages). Extraction started...`);
      setProcessing(true);
      await fetchStatus();
    } catch (err) {
      setError(err.message || "PDF upload failed.");
    } finally {
      setUploading(false);
    }
  };

  const handleProcessDefault = async (force = false) => {
    setError("");
    setMessage("");
    try {
      await api.processPdf({ force });
      setMessage("PDF knowledge extraction started across all pages...");
      setProcessing(true);
      await fetchStatus();
    } catch (err) {
      setError(err.message || "Could not start PDF processing.");
    }
  };

  const latestDoc = statusData?.latest_document;
  const pct =
    latestDoc && latestDoc.total_pages
      ? Math.min(100, Math.round((latestDoc.processed_pages / latestDoc.total_pages) * 100))
      : 0;

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      className="space-y-6 max-w-4xl mx-auto"
    >
      {/* Upload & Extraction Card */}
      <section className="bg-white rounded-3xl border border-slate-200 shadow-card p-6 sm:p-8 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-xl font-bold text-navy-800">
              Allen's Keynotes PDF Knowledge Engine
            </h1>
            <p className="text-xs sm:text-sm text-slate-500 mt-1">
              Extracts all pages (Materia Medica, Modalities, Comparisons, Repertorial Index & Bowel Nosodes) with OCR fallback and stores structured chunks in MongoDB.
            </p>
          </div>
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-skyaccent-100 text-navy-800">
            <Cpu className="w-3.5 h-3.5 text-skyaccent-600" />
            AI Engine: {health?.llm_provider || "local"}
          </span>
        </div>

        {/* Upload Dropzone */}
        <label className="block border-2 border-dashed border-skyaccent-300 hover:border-navy-700 bg-skyaccent-50/40 rounded-2xl p-6 text-center cursor-pointer transition-colors">
          <input
            type="file"
            accept="application/pdf,.pdf"
            onChange={handleUpload}
            disabled={uploading}
            className="hidden"
          />
          {uploading ? (
            <Loader2 className="w-9 h-9 text-navy-700 animate-spin mx-auto mb-2" />
          ) : (
            <FileUp className="w-9 h-9 text-skyaccent-600 mx-auto mb-2" />
          )}
          <div className="font-bold text-sm text-navy-800">
            {uploading ? "Uploading Allen's Keynotes.pdf..." : "Click to Upload Allen's Keynotes.pdf"}
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Automatically reads all 552 pages and skips publisher/boilerplate pages
          </p>
        </label>

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={() => handleProcessDefault(false)}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-navy-800 hover:bg-navy-700 text-white text-xs sm:text-sm font-semibold"
          >
            <Database className="w-4 h-4" />
            <span>Process Server PDF</span>
          </button>
          <button
            type="button"
            onClick={() => handleProcessDefault(true)}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl border border-slate-300 hover:bg-slate-50 text-slate-700 text-xs sm:text-sm font-semibold"
          >
            <RefreshCw className="w-4 h-4" />
            <span>Re-extract All Pages</span>
          </button>
        </div>

        {message && (
          <div className="p-3 rounded-xl bg-skyaccent-50 border border-skyaccent-200 text-navy-800 text-xs sm:text-sm">
            {message}
          </div>
        )}
        {error && (
          <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-red-700 text-xs sm:text-sm">
            {error}
          </div>
        )}

        {/* Latest Document Progress */}
        {latestDoc && (
          <div className="p-4 rounded-2xl bg-slate-50 border border-slate-200 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="font-bold text-sm text-navy-800">
                {latestDoc.filename} ({latestDoc.total_pages} pages)
              </div>
              <span
                className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-bold capitalize ${
                  latestDoc.status === "completed"
                    ? "bg-emerald-100 text-emerald-800"
                    : latestDoc.status === "failed"
                    ? "bg-red-100 text-red-800"
                    : "bg-skyaccent-100 text-navy-800"
                }`}
              >
                {latestDoc.status === "completed" ? (
                  <CheckCircle2 className="w-3.5 h-3.5" />
                ) : latestDoc.status === "processing" ? (
                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                ) : null}
                {latestDoc.status}
              </span>
            </div>

            <div className="w-full h-2.5 bg-slate-200 rounded-full overflow-hidden">
              <div
                className="h-full bg-skyaccent-500 transition-all duration-300"
                style={{ width: `${pct}%` }}
              />
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs text-slate-600">
              <div>
                Pages Read:{" "}
                <strong className="text-navy-800">
                  {latestDoc.processed_pages}/{latestDoc.total_pages}
                </strong>
              </div>
              <div>
                Chunks Stored:{" "}
                <strong className="text-navy-800">{latestDoc.extracted_chunks}</strong>
              </div>
              <div>
                OCR Pages: <strong className="text-navy-800">{latestDoc.ocr_pages}</strong>
              </div>
              <div>
                Skipped Boilerplate:{" "}
                <strong className="text-navy-800">{latestDoc.excluded_pages}</strong>
              </div>
            </div>
          </div>
        )}
      </section>

      {/* Organized Knowledge Categories */}
      <section className="bg-white rounded-2xl border border-slate-200 shadow-card p-5 sm:p-6">
        <h2 className="text-base font-bold text-navy-800 mb-3">
          Extracted Knowledge Categories
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
          {(topics?.categories || []).map((cat) => (
            <div
              key={cat.name}
              className="p-3.5 rounded-xl bg-slate-50 border border-slate-200/80"
            >
              <div className="font-semibold text-sm text-navy-800">{cat.name}</div>
              <div className="text-xs text-slate-500 mt-0.5">
                {cat.extracted_chunks} passages • {cat.available_questions} MCQs
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Educational Safety Notice */}
      <section className="p-4 rounded-2xl bg-navy-50 border border-navy-200 flex items-start gap-3 text-xs text-navy-800 leading-relaxed">
        <ShieldCheck className="w-5 h-5 text-navy-700 shrink-0 mt-0.5" />
        <div>
          <strong>Educational & Copyright Notice:</strong>{" "}
          {health?.disclaimer ||
            "This application is strictly for homeopathic exam preparation based on H.C. Allen's historical textbook. It does not offer personalized medical advice, diagnosis, or prescriptions, and does not redistribute the complete textbook publicly."}
        </div>
      </section>
    </motion.div>
  );
}

