import React from "react";
import { motion } from "framer-motion";
import { BookOpenCheck } from "lucide-react";

export default function SplashScreen() {
  return (
    <motion.div
      initial={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      transition={{ duration: 0.35 }}
      className="fixed inset-0 z-50 flex flex-col items-center justify-center bg-navy-800 text-white px-6"
    >
      <motion.div
        initial={{ scale: 0.85, opacity: 0 }}
        animate={{ scale: 1, opacity: 1 }}
        transition={{ duration: 0.4, ease: "easeOut" }}
        className="flex flex-col items-center text-center"
      >
        <div className="w-20 h-20 rounded-2xl bg-navy-700 border border-skyaccent-400/40 flex items-center justify-center shadow-2xl mb-5">
          <BookOpenCheck className="w-10 h-10 text-skyaccent-400" />
        </div>
        <h1 className="text-2xl font-bold tracking-tight">Allen's Keynotes</h1>
        <p className="text-skyaccent-100/90 text-sm mt-1">
          AI-Powered Unlimited Homeopathy MCQ Studio
        </p>
        <div className="mt-6 w-36 h-1.5 bg-navy-700 rounded-full overflow-hidden">
          <motion.div
            initial={{ x: "-100%" }}
            animate={{ x: "100%" }}
            transition={{ repeat: Infinity, duration: 1.1, ease: "easeInOut" }}
            className="h-full w-1/2 bg-skyaccent-400 rounded-full"
          />
        </div>
      </motion.div>
    </motion.div>
  );
}

