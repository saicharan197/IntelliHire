import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Briefcase, Calendar, RefreshCw, Sparkles, Users } from "lucide-react";
import { PipelineFunnelChart } from "@/components/charts/AnalyticsCharts";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ApiErrorAlert, LoadingState } from "@/components/ui/api-feedback";
import { apiRequest } from "@/lib/api";
import { formatDateTime } from "@/lib/utils";
import type { AnalyticsOverview, FunnelStagePoint, Interview, Job } from "@/types";

export function RecruiterDashboard() {
  const [overview, setOverview] = useState<AnalyticsOverview | null>(null);
  const [funnel, setFunnel] = useState<FunnelStagePoint[]>([]);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [interviews, setInterviews] = useState<Interview[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadDashboard = async () => {
    setError("");
    setLoading(true);
    try {
      const [ov, fn, jb, iv] = await Promise.all([
        apiRequest<AnalyticsOverview>("/analytics/overview"),
        apiRequest<FunnelStagePoint[]>("/analytics/funnel"),
        apiRequest<Job[]>("/jobs?mine_only=true"),
        apiRequest<Interview[]>("/interviews"),
      ]);
      setOverview(ov);
      setFunnel(fn);
      setJobs(jb);
      setInterviews(iv);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load recruiter workspace.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadDashboard();
    const intervalId = window.setInterval(() => void loadDashboard(), 30_000);
    return () => window.clearInterval(intervalId);
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Recruiter Workspace</h1>
          <p className="text-sm text-muted-foreground">Monitor open requisitions, AI-ranked applicants, and interviews.</p>
        </div>
        <Button asChild>
          <Link to="/recruiter/jobs">
            Manage Jobs <ArrowRight className="h-4 w-4 ml-2" />
          </Link>
        </Button>
        <Button size="icon" variant="outline" onClick={() => void loadDashboard()} disabled={loading} aria-label="Refresh dashboard" title="Refresh dashboard">
          <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
        </Button>
      </div>

      {error && <ApiErrorAlert message={error} onRetry={() => void loadDashboard()} />}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="pb-2 flex flex-row items-center justify-between space-y-0">
            <CardTitle className="text-xs font-medium text-muted-foreground">Active Requisitions</CardTitle>
            <Briefcase className="h-4 w-4 text-primary" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{overview?.open_jobs ?? "—"}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2 flex flex-row items-center justify-between space-y-0">
            <CardTitle className="text-xs font-medium text-muted-foreground">Total Applications</CardTitle>
            <Users className="h-4 w-4 text-primary" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{overview?.total_applications ?? "—"}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2 flex flex-row items-center justify-between space-y-0">
            <CardTitle className="text-xs font-medium text-muted-foreground">Average AI Match</CardTitle>
            <Sparkles className="h-4 w-4 text-primary" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{overview ? `${overview.avg_match_score}%` : "—"}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2 flex flex-row items-center justify-between space-y-0">
            <CardTitle className="text-xs font-medium text-muted-foreground">Upcoming Interviews</CardTitle>
            <Calendar className="h-4 w-4 text-primary" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{overview?.interviews_scheduled ?? "—"}</div>
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Pipeline Funnel</CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? <LoadingState label="Refreshing pipeline..." /> : <PipelineFunnelChart data={funnel} />}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Open Jobs & Ranked Applicants</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {loading ? <LoadingState label="Loading requisitions..." /> : jobs.length === 0 ? (
              <p className="text-sm text-muted-foreground">No jobs created yet.</p>
            ) : (
              jobs.slice(0, 5).map((job) => (
                <div key={job.id} className="flex items-center justify-between rounded-lg border p-3">
                  <div>
                    <div className="font-semibold text-sm">{job.title}</div>
                    <div className="text-xs text-muted-foreground">
                      {job.department} • {job.location}
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge variant="secondary">{job.applicant_count} applicants</Badge>
                    <Button size="sm" variant="outline" asChild>
                      <Link to={`/recruiter/jobs/${job.id}/candidates`}>View Ranking</Link>
                    </Button>
                  </div>
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Upcoming & Recent Interviews</CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? <LoadingState label="Loading interviews..." /> : interviews.length === 0 ? (
            <p className="text-sm text-muted-foreground">No interviews scheduled yet.</p>
          ) : (
            <div className="space-y-2">
              {interviews.slice(0, 5).map((iv) => (
                <div key={iv.id} className="flex flex-wrap items-center justify-between rounded-lg border p-3 text-sm">
                  <div>
                    <div className="font-medium">
                      {iv.candidate_name} — <span className="text-muted-foreground">{iv.job_title}</span>
                    </div>
                    <div className="text-xs text-muted-foreground">
                      Interviewer: {iv.interviewer_name} • {formatDateTime(iv.scheduled_at)} ({iv.duration_minutes}m)
                    </div>
                  </div>
                  <Badge variant="outline" className="capitalize">
                    {iv.interview_type.replace("_", " ")} • {iv.status}
                  </Badge>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
