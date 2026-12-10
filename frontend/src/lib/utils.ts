import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatDate(iso?: string | null): string {
  if (!iso) return "—";
  return new Date(iso).toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

export function formatDateTime(iso?: string | null): string {
  if (!iso) return "—";
  return new Date(iso).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function scoreColorClass(score: number): string {
  if (score >= 75) return "text-emerald-700 bg-emerald-50 border-emerald-200";
  if (score >= 50) return "text-amber-700 bg-amber-50 border-amber-200";
  return "text-rose-700 bg-rose-50 border-rose-200";
}

export function stageBadgeClass(stage: string): string {
  switch (stage) {
    case "applied":
      return "bg-slate-100 text-slate-700 border-slate-200";
    case "screening":
      return "bg-sky-100 text-sky-700 border-sky-200";
    case "shortlisted":
      return "bg-indigo-100 text-indigo-700 border-indigo-200";
    case "interview":
      return "bg-violet-100 text-violet-700 border-violet-200";
    case "offer":
      return "bg-amber-100 text-amber-800 border-amber-200";
    case "hired":
      return "bg-emerald-100 text-emerald-700 border-emerald-200";
    case "rejected":
      return "bg-rose-100 text-rose-700 border-rose-200";
    default:
      return "bg-slate-100 text-slate-700 border-slate-200";
  }
}
