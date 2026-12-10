import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, CalendarPlus, Eye, RefreshCw, Sparkles } from "lucide-react";
import { MatchBreakdownModal } from "@/components/candidates/MatchBreakdownModal";
import { InterviewScheduleModal } from "@/components/interviews/InterviewScheduleModal";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { ApiErrorAlert, LoadingState } from "@/components/ui/api-feedback";
import { apiRequest } from "@/lib/api";
import { scoreColorClass, stageBadgeClass } from "@/lib/utils";
import type { Application, ApplicationStage, Job } from "@/types";

const STAGES: ApplicationStage[] = [
  "applied",
  "screening",
  "shortlisted",
  "interview",
  "offer",
  "hired",
  "rejected",
];

export function JobCandidatesPage() {
  const { jobId } = useParams<{ jobId: string }>();
  const [job, setJob] = useState<Job | null>(null);
  const [applications, setApplications] = useState<Application[]>([]);
  const [stageFilter, setStageFilter] = useState("");
  const [minScore, setMinScore] = useState("");
  const [ranking, setRanking] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [updatingApplicationId, setUpdatingApplicationId] = useState<string | null>(null);
  const [selectedApp, setSelectedApp] = useState<Application | null>(null);
  const [interviewApp, setInterviewApp] = useState<Application | null>(null);

  const loadData = async () => {
    if (!jobId) return;
    setLoading(true);
    setError("");
    const params = new URLSearchParams();
    if (stageFilter) params.set("stage", stageFilter);
    if (minScore) params.set("min_score", minScore);
    const qs = params.toString() ? `?${params.toString()}` : "";

    try {
      const [j, apps] = await Promise.all([
        apiRequest<Job>(`/jobs/${jobId}`),
        apiRequest<Application[]>(`/jobs/${jobId}/applications${qs}`),
      ]);
      setJob(j);
      setApplications(apps);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load applicant rankings.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadData();
  }, [jobId, stageFilter, minScore]);

  const handleRerank = async () => {
    if (!jobId) return;
    setRanking(true);
    setError("");
    try {
      const ranked = await apiRequest<Application[]>(`/jobs/${jobId}/rank`, { method: "POST" });
      setApplications(ranked);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to re-run candidate ranking.");
    } finally {
      setRanking(false);
    }
  };

  const handleStageChange = async (appId: string, stage: ApplicationStage) => {
    setUpdatingApplicationId(appId);
    setError("");
    try {
      await apiRequest(`/applications/${appId}/stage`, {
        method: "PATCH",
        body: JSON.stringify({ stage }),
      });
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to update application stage.");
    } finally {
      setUpdatingApplicationId(null);
    }
  };

  const handleScheduleInterview = async (payload: Record<string, unknown>) => {
    await apiRequest("/interviews", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    await loadData();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <Link to="/recruiter/jobs" className="text-xs text-primary flex items-center gap-1 mb-1 hover:underline">
            <ArrowLeft className="h-3.5 w-3.5" /> Back to Jobs
          </Link>
          <h1 className="text-2xl font-bold tracking-tight">{job?.title || "Candidate Ranking"}</h1>
          {job && (
            <p className="text-sm text-muted-foreground">
              {job.department} • {job.location} • Required: {job.required_skills.join(", ")}
            </p>
          )}
        </div>
        <Button onClick={handleRerank} disabled={ranking}>
          <RefreshCw className={`h-4 w-4 mr-2 ${ranking ? "animate-spin" : ""}`} />
          {ranking ? "Re-Scoring..." : "Re-Run AI Ranking"}
        </Button>
      </div>

      {error && <ApiErrorAlert message={error} onRetry={() => void loadData()} />}

      <Card>
        <CardHeader className="pb-3 flex flex-wrap flex-row items-center justify-between gap-3">
          <CardTitle className="flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-primary" />
            AI-Ranked Candidate Leaderboard ({applications.length})
          </CardTitle>
          <div className="flex flex-wrap items-center gap-2">
            <select
              value={stageFilter}
              onChange={(e) => setStageFilter(e.target.value)}
              className="h-9 rounded-md border border-input bg-background px-3 text-xs capitalize"
            >
              <option value="">All Stages</option>
              {STAGES.map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
            <Input
              type="number"
              min="0"
              max="100"
              placeholder="Min AI Score %"
              value={minScore}
              onChange={(e) => setMinScore(e.target.value)}
              className="w-36 text-xs"
            />
          </div>
        </CardHeader>
        <CardContent>
          {loading ? <LoadingState label="Loading ranked applicants..." /> : applications.length === 0 ? (
            <p className="text-sm text-muted-foreground py-6 text-center">No matching applicants found.</p>
          ) : (
            <div className="space-y-3">
              {applications.map((app) => (
                <div
                  key={app.id}
                  className="rounded-xl border bg-white p-4 flex flex-col lg:flex-row lg:items-center justify-between gap-4 hover:border-primary/40 transition-colors"
                >
                  <div className="space-y-2 flex-1">
                    <div className="flex flex-wrap items-center gap-2.5">
                      <span className="inline-flex h-7 w-7 items-center justify-center rounded-full bg-slate-900 text-white text-xs font-bold">
                        #{app.rank_position ?? "—"}
                      </span>
                      <span className="font-semibold text-base">{app.candidate_name}</span>
                      <Badge className={scoreColorClass(app.ai_match_score)}>
                        {app.ai_match_score.toFixed(1)}% Overall Fit
                      </Badge>
                      <Badge className={stageBadgeClass(app.stage)}>{app.stage}</Badge>
                    </div>

                    <div className="text-xs text-muted-foreground flex flex-wrap gap-3">
                      <span>Semantic: {app.semantic_similarity_score.toFixed(1)}%</span>
                      <span>•</span>
                      <span>Skills: {app.skill_match_score.toFixed(1)}%</span>
                      <span>•</span>
                      <span>Experience: {app.experience_score.toFixed(1)}% ({app.estimated_experience_years} yrs)</span>
                      <span>•</span>
                      <span>Education: {app.education_score.toFixed(1)}%</span>
                    </div>

                    {app.ai_summary && <p className="text-xs text-slate-600">{app.ai_summary}</p>}

                    <div className="flex flex-wrap gap-1">
                      {app.matched_skills.slice(0, 6).map((s) => (
                        <Badge key={s} className="bg-emerald-50 text-emerald-700 border-emerald-200 text-[11px]">
                          {s}
                        </Badge>
                      ))}
                      {app.missing_skills.slice(0, 3).map((s) => (
                        <Badge key={s} className="bg-rose-50 text-rose-700 border-rose-200 text-[11px]">
                          missing: {s}
                        </Badge>
                      ))}
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <select
                      value={app.stage}
                      onChange={(e) => handleStageChange(app.id, e.target.value as ApplicationStage)}
                      disabled={updatingApplicationId === app.id}
                      className="h-8 rounded-md border border-input bg-background px-2.5 text-xs capitalize"
                    >
                      {STAGES.map((s) => (
                        <option key={s} value={s}>{s}</option>
                      ))}
                    </select>
                    <Button size="sm" variant="outline" onClick={() => setSelectedApp(app)}>
                      <Eye className="h-3.5 w-3.5 mr-1" /> Analysis
                    </Button>
                    <Button size="sm" onClick={() => setInterviewApp(app)}>
                      <CalendarPlus className="h-3.5 w-3.5 mr-1" /> Interview
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      <MatchBreakdownModal
        application={selectedApp}
        open={Boolean(selectedApp)}
        onOpenChange={(open) => !open && setSelectedApp(null)}
      />

      <InterviewScheduleModal
        open={Boolean(interviewApp)}
        onOpenChange={(open) => !open && setInterviewApp(null)}
        applicationId={interviewApp?.id ?? null}
        candidateName={interviewApp?.candidate_name}
        onScheduled={handleScheduleInterview}
      />
    </div>
  );
}
