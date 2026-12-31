import React from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";

export default function Pagination({ page, totalCount, pageSize = 12, onPageChange }) {
  const totalPages = Math.max(1, Math.ceil(totalCount / pageSize));
  if (totalPages <= 1) return null;

  return (
    <div className="flex items-center justify-center gap-2 mt-8">
      <button
        type="button"
        disabled={page <= 1}
        onClick={() => onPageChange(page - 1)}
        className="px-3 py-1.5 rounded-lg border border-slate-300 bg-white text-sm font-medium disabled:opacity-40 hover:bg-slate-50 flex items-center gap-1"
      >
        <ChevronLeft className="w-4 h-4" /> Prev
      </button>

      <span className="text-sm text-slate-600 px-3">
        Page <span className="font-semibold">{page}</span> of{" "}
        <span className="font-semibold">{totalPages}</span>
      </span>

      <button
        type="button"
        disabled={page >= totalPages}
        onClick={() => onPageChange(page + 1)}
        className="px-3 py-1.5 rounded-lg border border-slate-300 bg-white text-sm font-medium disabled:opacity-40 hover:bg-slate-50 flex items-center gap-1"
      >
        Next <ChevronRight className="w-4 h-4" />
      </button>
    </div>
  );
}
