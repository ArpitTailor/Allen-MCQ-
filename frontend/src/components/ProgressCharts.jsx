import React from "react";
import { motion } from "framer-motion";
import { TrendingUp, Award } from "lucide-react";

export function CircularAccuracy({ percentage = 0, size = 132, strokeWidth = 11, label = "Accuracy" }) {
  const clamped = Math.max(0, Math.min(100, Number(percentage) || 0));
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (clamped / 100) * circumference;

  const strokeColor =
    clamped >= 75 ? "#10B981" : clamped >= 50 ? "#0EA5E9" : "#EF4444";

  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="transparent"
          stroke="#E2E8F0"
          strokeWidth={strokeWidth}
        />
        <motion.circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="transparent"
          stroke={strokeColor}
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          strokeDasharray={circumference}
          initial={{ strokeDashoffset: circumference }}
          animate={{ strokeDashoffset: offset }}
          transition={{ duration: 0.8, ease: "easeOut" }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
        <span className="text-2xl font-bold text-navy-800">{clamped}%</span>
        <span className="text-[11px] font-medium text-slate-500">{label}</span>
      </div>
    </div>
  );
}

export default function ProgressCharts({ progress }) {
  const dailySeries = progress?.daily_series || [];
  const categoryBreakdown = progress?.category_breakdown || [];
  const maxAttempted = Math.max(1, ...dailySeries.map((d) => d.attempted || 0));

  return (
    <section className="bg-white rounded-2xl border border-slate-200/80 shadow-card p-5">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-xl bg-skyaccent-100 text-skyaccent-600 flex items-center justify-center">
            <TrendingUp className="w-4 h-4" />
          </div>
          <div>
            <h2 className="text-base sm:text-lg font-bold text-navy-800">
              Your Learning Progress
            </h2>
            <p className="text-xs text-slate-500">
              Daily practice volume & topic accuracy
            </p>
          </div>
        </div>
        <CircularAccuracy
          percentage={progress?.overall_accuracy || 0}
          size={76}
          strokeWidth={7}
          label="Overall"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mt-2">
        {/* Daily Practice Statistics */}
        <div className="bg-slate-50 rounded-xl p-4 border border-slate-100">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-3">
            Daily Practice Statistics
          </h3>
          {dailySeries.length === 0 ? (
            <div className="h-36 flex items-center justify-center text-xs text-slate-400 text-center px-4">
              Answer your first batch of MCQs to unlock daily performance charts.
            </div>
          ) : (
            <div className="h-40 flex items-end gap-2 pt-4">
              {dailySeries.slice(-7).map((day) => {
                const totalHeight = Math.max(12, Math.round((day.attempted / maxAttempted) * 100));
                const correctPct = day.attempted ? Math.round((day.correct / day.attempted) * 100) : 0;
                return (
                  <div key={day.date} className="flex-1 flex flex-col items-center gap-1.5">
                    <span className="text-[10px] font-semibold text-slate-600">
                      {day.attempted}
                    </span>
                    <div
                      className="w-full max-w-[32px] bg-red-200 rounded-t-lg overflow-hidden flex flex-col justify-end"
                      style={{ height: `${totalHeight}%` }}
                      title={`${day.date}: ${day.correct}/${day.attempted} correct (${day.accuracy}%)`}
                    >
                      <motion.div
                        initial={{ height: 0 }}
                        animate={{ height: `${correctPct}%` }}
                        transition={{ duration: 0.5 }}
                        className="w-full bg-emerald-500"
                      />
                    </div>
                    <span className="text-[10px] text-slate-500 truncate">
                      {day.date.slice(5)}
                    </span>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Subject / Category Mastery */}
        <div className="bg-slate-50 rounded-xl p-4 border border-slate-100">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Topic Accuracy Breakdown
            </h3>
            <Award className="w-4 h-4 text-skyaccent-600" />
          </div>
          {categoryBreakdown.length === 0 ? (
            <div className="h-36 flex items-center justify-center text-xs text-slate-400 text-center px-4">
              Topic accuracy across Materia Medica, Modalities, and Bowel Nosodes will appear here.
            </div>
          ) : (
            <div className="space-y-3 max-h-40 overflow-y-auto pr-1">
              {categoryBreakdown.slice(0, 6).map((cat) => (
                <div key={cat.category}>
                  <div className="flex justify-between text-xs mb-1">
                    <span className="font-medium text-slate-700 truncate pr-2">
                      {cat.category}
                    </span>
                    <span className="text-slate-500 shrink-0">
                      {cat.correct}/{cat.attempted} ({cat.accuracy}%)
                    </span>
                  </div>
                  <div className="w-full h-2 bg-slate-200 rounded-full overflow-hidden">
                    <motion.div
                      initial={{ width: 0 }}
                      animate={{ width: `${cat.accuracy}%` }}
                      transition={{ duration: 0.5 }}
                      className={`h-full rounded-full ${
                        cat.accuracy >= 75
                          ? "bg-emerald-500"
                          : cat.accuracy >= 50
                          ? "bg-skyaccent-500"
                          : "bg-amber-500"
                      }`}
                    />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}

