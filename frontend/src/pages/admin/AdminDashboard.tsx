import { useEffect, useState } from "react";
import { Briefcase, Calendar, CheckCircle2, RefreshCw, Sparkles, Users } from "lucide-react";
import { PipelineFunnelChart, ScoreDistributionChart } from "@/components/charts/AnalyticsCharts";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ApiErrorAlert, LoadingState } from "@/components/ui/api-feedback";
import { apiRequest } from "@/lib/api";
import type { AnalyticsOverview, FunnelStagePoint, ScoreBucketPoint, TopJobMetric } from "@/types";

export function AdminDashboard() {
  const [overview, setOverview] = useState<AnalyticsOverview | null>(null);
  const [funnel, setFunnel] = useState<FunnelStagePoint[]>([]);
  const [scores, setScores] = useState<ScoreBucketPoint[]>([]);
  const [topJobs, setTopJobs] = useState<TopJobMetric[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadDashboard = async () => {
    setError("");
    setLoading(true);
    try {
      const [ov, fn, sc, tj] = await Promise.all([
        apiRequest<AnalyticsOverview>("/analytics/overview"),
        apiRequest<FunnelStagePoint[]>("/analytics/funnel"),
        apiRequest<ScoreBucketPoint[]>("/analytics/score-distribution"),
        apiRequest<TopJobMetric[]>("/analytics/top-jobs"),
      ]);
      setOverview(ov);
      setFunnel(fn);
      setScores(sc);
      setTopJobs(tj);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load platform analytics.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadDashboard();
    const intervalId = window.setInterval(() => void loadDashboard(), 30_000);
    return () => window.clearInterval(intervalId);
  }, []);

  const kpis = [
    { label: "Open / Total Jobs", value: overview ? `${overview.open_jobs} / ${overview.total_jobs}` : "—", icon: Briefcase },
    { label: "Total Candidates", value: overview?.total_candidates ?? "—", icon: Users },
    { label: "Avg AI Match Score", value: overview ? `${overview.avg_match_score}%` : "—", icon: Sparkles },
    { label: "Scheduled Interviews", value: overview?.interviews_scheduled ?? "—", icon: Calendar },
    { label: "Total Hires", value: overview?.hired_count ?? "—", icon: CheckCircle2 },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Admin Control Center</h1>
          <p className="text-sm text-muted-foreground">Platform-wide hiring velocity, AI match quality, and pipeline health.</p>
        </div>
        <Button size="icon" variant="outline" onClick={() => void loadDashboard()} disabled={loading} aria-label="Refresh analytics" title="Refresh analytics">
          <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
        </Button>
      </div>

      {error && <ApiErrorAlert message={error} onRetry={() => void loadDashboard()} />}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        {kpis.map((k) => {
          const Icon = k.icon;
          return (
            <Card key={k.label}>
              <CardHeader className="pb-2 flex flex-row items-center justify-between space-y-0">
                <CardTitle className="text-xs font-medium text-muted-foreground">{k.label}</CardTitle>
                <Icon className="h-4 w-4 text-primary" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{k.value}</div>
              </CardContent>
            </Card>
          );
        })}
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Recruitment Pipeline Funnel</CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? <LoadingState label="Refreshing funnel..." /> : <PipelineFunnelChart data={funnel} />}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>AI Match Score Distribution</CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? <LoadingState label="Refreshing score distribution..." /> : <ScoreDistributionChart data={scores} />}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Top Performing Job Requisitions</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b text-left text-xs text-muted-foreground">
                  <th className="pb-2">Job Title</th>
                  <th className="pb-2">Applicants</th>
                  <th className="pb-2">Avg AI Fit</th>
                  <th className="pb-2">Hired</th>
                </tr>
              </thead>
              <tbody>
                {!loading && topJobs.length === 0 ? <tr><td colSpan={4} className="py-6 text-center text-muted-foreground">No job analytics available yet.</td></tr> : topJobs.map((job) => (
                  <tr key={job.job_id} className="border-b last:border-0">
                    <td className="py-2.5 font-medium">{job.title}</td>
                    <td className="py-2.5">{job.applicants}</td>
                    <td className="py-2.5">{job.avg_score}%</td>
                    <td className="py-2.5">{job.hired}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
