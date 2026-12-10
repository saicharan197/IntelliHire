import { CheckCircle2, Sparkles, XCircle } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Progress } from "@/components/ui/progress";
import { formatDateTime, scoreColorClass, stageBadgeClass } from "@/lib/utils";
import type { Application } from "@/types";

export function MatchBreakdownModal({
  application,
  open,
  onOpenChange,
}: {
  application: Application | null;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  if (!application) return null;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <DialogTitle className="flex items-center justify-between pr-6">
            <span>{application.candidate_name} — AI Match Analysis</span>
            <Badge className={scoreColorClass(application.ai_match_score)}>
              {application.ai_match_score.toFixed(1)}% Fit
            </Badge>
          </DialogTitle>
        </DialogHeader>

        <div className="space-y-5 text-sm">
          <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
            <span>{application.candidate_email}</span>
            <span>•</span>
            <span>Resume: {application.resume_file_name}</span>
            <span>•</span>
            <span>Est. {application.estimated_experience_years} yrs exp</span>
            <Badge className={stageBadgeClass(application.stage)}>{application.stage}</Badge>
          </div>

          {application.ai_summary && (
            <div className="rounded-lg border bg-indigo-50/60 p-3.5 text-slate-800 flex gap-2.5">
              <Sparkles className="h-4 w-4 text-primary shrink-0 mt-0.5" />
              <p>{application.ai_summary}</p>
            </div>
          )}

          <div className="grid gap-3">
            <div>
              <div className="flex justify-between text-xs font-medium mb-1">
                <span>Semantic Similarity</span>
                <span>{application.semantic_similarity_score.toFixed(1)}%</span>
              </div>
              <Progress value={application.semantic_similarity_score} />
            </div>
            <div>
              <div className="flex justify-between text-xs font-medium mb-1">
                <span>Skill Coverage</span>
                <span>{application.skill_match_score.toFixed(1)}%</span>
              </div>
              <Progress value={application.skill_match_score} />
            </div>
            <div>
              <div className="flex justify-between text-xs font-medium mb-1">
                <span>Experience Alignment</span>
                <span>{application.experience_score.toFixed(1)}%</span>
              </div>
              <Progress value={application.experience_score} />
            </div>
            <div>
              <div className="flex justify-between text-xs font-medium mb-1">
                <span>Education Alignment</span>
                <span>{application.education_score.toFixed(1)}%</span>
              </div>
              <Progress value={application.education_score} />
            </div>
          </div>

          <div className="grid md:grid-cols-2 gap-4">
            <div className="rounded-lg border p-3">
              <div className="font-medium text-xs uppercase tracking-wide text-emerald-700 mb-2 flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4" />
                Matched Skills ({application.matched_skills.length})
              </div>
              <div className="flex flex-wrap gap-1.5">
                {application.matched_skills.length ? (
                  application.matched_skills.map((skill) => (
                    <Badge key={skill} className="bg-emerald-50 text-emerald-700 border-emerald-200">
                      {skill}
                    </Badge>
                  ))
                ) : (
                  <span className="text-xs text-muted-foreground">None matched</span>
                )}
              </div>
            </div>

            <div className="rounded-lg border p-3">
              <div className="font-medium text-xs uppercase tracking-wide text-rose-700 mb-2 flex items-center gap-1.5">
                <XCircle className="h-4 w-4" />
                Missing Required Skills ({application.missing_skills.length})
              </div>
              <div className="flex flex-wrap gap-1.5">
                {application.missing_skills.length ? (
                  application.missing_skills.map((skill) => (
                    <Badge key={skill} className="bg-rose-50 text-rose-700 border-rose-200">
                      {skill}
                    </Badge>
                  ))
                ) : (
                  <span className="text-xs text-emerald-700">All required skills covered</span>
                )}
              </div>
            </div>
          </div>

          {application.stage_logs.length > 0 && (
            <div>
              <div className="font-medium text-xs uppercase tracking-wide text-muted-foreground mb-2">
                Pipeline Stage History
              </div>
              <div className="space-y-2 max-h-40 overflow-y-auto">
                {application.stage_logs.map((log) => (
                  <div key={log.id} className="flex items-start justify-between text-xs border-l-2 border-primary/40 pl-3 py-0.5">
                    <div>
                      <span className="font-medium capitalize">{log.from_stage || "new"}</span> →{" "}
                      <span className="font-semibold capitalize text-primary">{log.to_stage}</span>
                      {log.note && <div className="text-muted-foreground">{log.note}</div>}
                    </div>
                    <span className="text-muted-foreground whitespace-nowrap ml-2">
                      {formatDateTime(log.changed_at)}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
}
