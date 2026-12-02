import React from 'react';
import { Star } from 'lucide-react';

export const ReviewIntelligencePage: React.FC = () => (
  <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
    <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-indigo-50 border border-indigo-200 text-indigo-700 text-xs font-bold mb-3">
      <Star className="w-3.5 h-3.5" /> Review Analysis
    </div>
    <h1 className="text-2xl sm:text-3xl font-black text-slate-900 tracking-tight">
      Review Intelligence
    </h1>
    <div className="mt-5 rounded-2xl border border-amber-200 bg-amber-50 p-5 text-sm leading-relaxed text-amber-950">
      Review sentiment and sample review records are not shown because the stored
      database may contain demo data. This app does not currently have a
      source-validated review retrieval pipeline, so ratings and sentiment
      summaries cannot be presented as real buyer feedback.
    </div>
  </div>
);
