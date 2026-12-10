import { useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  HiringTrendChart,
  PipelineFunnelChart,
  ScoreDistributionChart,
} from "@/components/charts/AnalyticsCharts";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ApiErrorAlert, LoadingState } from "@/components/ui/api-feedback";
import { apiRequest } from "@/lib/api";
import type { FunnelStagePoint, HiringTrendPoint, Job, ScoreBucketPoint } from "@/types";

export function AnalyticsPage() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [selectedJobId, setSelectedJobId] = useState("");
  const [funnel, setFunnel] = useState<FunnelStagePoint[]>([]);
  const [scores, setScores] = useState<ScoreBucketPoint[]>([]);
  const [trends, setTrends] = useState<HiringTrendPoint[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [updatedAt, setUpdatedAt] = useState<Date | null>(null);

  const loadAnalytics = async () => {
    setError("");
    setLoading(true);
    const qs = selectedJobId ? `?job_id=${encodeURIComponent(selectedJobId)}` : "";
    try {
      const [jobData, trendData, funnelData, scoreData] = await Promise.all([
        apiRequest<Job[]>("/jobs"),
        apiRequest<HiringTrendPoint[]>("/analytics/hiring-trends"),
        apiRequest<FunnelStagePoint[]>(`/analytics/funnel${qs}`),
        apiRequest<ScoreBucketPoint[]>(`/analytics/score-distribution${qs}`),
      ]);
      setJobs(jobData);
      setTrends(trendData);
      setFunnel(funnelData);
      setScores(scoreData);
      setUpdatedAt(new Date());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load recruitment analytics.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadAnalytics();
    const intervalId = window.setInterval(() => void loadAnalytics(), 30_000);
    return () => window.clearInterval(intervalId);
  }, [selectedJobId]);

  const handleJobChange = (jobId: string) => {
    setSelectedJobId(jobId);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Recruitment Analytics</h1>
          <p className="text-sm text-muted-foreground">Conversion funnel, AI match score quality, and hiring trends.</p>
          {updatedAt && <p className="mt-1 text-xs text-muted-foreground">Updated {updatedAt.toLocaleTimeString()}</p>}
        </div>
        <div className="flex items-center gap-2">
          <select
            value={selectedJobId}
            onChange={(e) => handleJobChange(e.target.value)}
            className="h-9 rounded-md border border-input bg-background px-3 text-sm"
          >
            <option value="">All Job Requisitions</option>
            {jobs.map((j) => (
              <option key={j.id} value={j.id}>{j.title}</option>
            ))}
          </select>
          <Button size="icon" variant="outline" onClick={() => void loadAnalytics()} disabled={loading} aria-label="Refresh analytics" title="Refresh analytics">
            <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
          </Button>
        </div>
      </div>

      {error && <ApiErrorAlert message={error} onRetry={() => void loadAnalytics()} />}

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader><CardTitle>Stage Conversion Funnel</CardTitle></CardHeader>
          <CardContent>{loading ? <LoadingState label="Refreshing funnel..." /> : <PipelineFunnelChart data={funnel} />}</CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>AI Candidate Fit Score Distribution</CardTitle></CardHeader>
          <CardContent>{loading ? <LoadingState label="Refreshing score distribution..." /> : <ScoreDistributionChart data={scores} />}</CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader><CardTitle>Hiring Activity Over Time</CardTitle></CardHeader>
        <CardContent>{loading ? <LoadingState label="Refreshing hiring trends..." /> : <HiringTrendChart data={trends} />}</CardContent>
      </Card>
    </div>
  );
}
