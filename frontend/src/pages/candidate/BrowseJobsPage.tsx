import { useEffect, useState } from "react";
import { CheckCircle2, Search, Sparkles } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { apiRequest } from "@/lib/api";
import type { Application, Job, JobRecommendation, Resume } from "@/types";

export function BrowseJobsPage() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [recommendations, setRecommendations] = useState<JobRecommendation[]>([]);
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [appliedJobIds, setAppliedJobIds] = useState<Set<string>>(new Set());
  const [selectedResumeId, setSelectedResumeId] = useState("");
  const [query, setQuery] = useState("");
  const [applyingId, setApplyingId] = useState<string | null>(null);
  const [feedback, setFeedback] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadAll = async (q = "") => {
    setLoading(true);
    setError("");
    const qs = q ? `?q=${encodeURIComponent(q)}` : "";
    try {
      const [jb, rs, apps] = await Promise.all([
        apiRequest<Job[]>(`/jobs${qs}`),
        apiRequest<Resume[]>("/resumes/me"),
        apiRequest<Application[]>("/applications/me"),
      ]);
      const recs = rs.some((resume) => resume.parsing_status === "completed")
        ? await apiRequest<JobRecommendation[]>("/matching/candidates/me/recommended-jobs")
        : [];
      setJobs(jb);
      setResumes(rs);
      setRecommendations(recs);
      setAppliedJobIds(new Set(apps.map((a) => a.job_id)));
      if (rs.length > 0 && !selectedResumeId) {
        const primary = rs.find((r) => r.is_primary) || rs[0];
        setSelectedResumeId(primary.id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load jobs.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadAll();
  }, []);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    void loadAll(query);
  };

  const handleApply = async (jobId: string) => {
    if (!selectedResumeId) {
      setFeedback("Please upload a PDF resume on the My Resumes page before applying.");
      return;
    }
    setApplyingId(jobId);
    setFeedback("");
    try {
      const app = await apiRequest<Application>("/applications", {
        method: "POST",
        body: JSON.stringify({ job_id: jobId, resume_id: selectedResumeId }),
      });
      setAppliedJobIds((prev) => new Set([...prev, jobId]));
      setFeedback(`Application submitted for "${app.job_title}"! AI fit score: ${app.ai_match_score.toFixed(1)}%.`);
    } catch (err) {
      setFeedback(err instanceof Error ? err.message : "Failed to apply");
    } finally {
      setApplyingId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Open Positions</h1>
          <p className="text-sm text-muted-foreground">Apply with your AI-parsed PDF resume for instant semantic matching.</p>
        </div>

        <form onSubmit={handleSearch} className="flex gap-2">
          <div className="relative">
            <Search className="h-4 w-4 absolute left-2.5 top-2.5 text-muted-foreground" />
            <Input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search title, skill, location..."
              className="pl-8 w-64"
            />
          </div>
          <Button type="submit" variant="outline">Search</Button>
        </form>
      </div>

      {resumes.length > 0 && (
        <div className="rounded-lg border bg-white p-3.5 flex flex-wrap items-center justify-between gap-3 text-sm">
          <span className="font-medium">Active Resume for Applications:</span>
          <select
            value={selectedResumeId}
            onChange={(e) => setSelectedResumeId(e.target.value)}
            className="h-9 rounded-md border border-input bg-background px-3 text-sm"
          >
            {resumes.map((r) => (
              <option key={r.id} value={r.id}>
                {r.file_name} ({r.extracted_skills.length} skills extracted)
              </option>
            ))}
          </select>
        </div>
      )}

      {feedback && (
        <div className="rounded-lg border border-indigo-200 bg-indigo-50 p-3 text-sm text-indigo-900 flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-primary shrink-0" />
          {feedback}
        </div>
      )}

      {error && (
        <div role="alert" className="flex items-center justify-between gap-3 rounded-md border border-rose-200 bg-rose-50 p-3 text-sm text-rose-800">
          <span>{error}</span>
          <Button size="sm" variant="outline" onClick={() => void loadAll(query)}>Retry</Button>
        </div>
      )}

      <div className="grid gap-4">
        {loading ? (
          <Card><CardContent className="py-10 text-center text-sm text-muted-foreground">Loading open positions...</CardContent></Card>
        ) : jobs.length === 0 ? (
          <Card><CardContent className="py-10 text-center text-sm text-muted-foreground">No open positions found.</CardContent></Card>
        ) : jobs.map((job) => {
          const applied = appliedJobIds.has(job.id);
          const recommendation = recommendations.find((item) => item.job_id === job.id);
          return (
            <Card key={job.id}>
              <CardHeader className="pb-2">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <CardTitle className="text-lg">{job.title}</CardTitle>
                    <p className="text-xs text-muted-foreground mt-1">
                      {job.department} • {job.location} • {job.experience_min}–{job.experience_max} yrs
                      {job.salary_range ? ` • ${job.salary_range}` : ""}
                    </p>
                  </div>
                  {applied ? (
                    <Badge className="bg-emerald-50 text-emerald-700 border-emerald-200 flex items-center gap-1">
                      <CheckCircle2 className="h-3.5 w-3.5" /> Applied
                    </Badge>
                  ) : (
                    <Button
                      onClick={() => handleApply(job.id)}
                      disabled={applyingId === job.id || resumes.length === 0}
                    >
                      {applyingId === job.id ? "Applying..." : "Apply Now"}
                    </Button>
                  )}
                </div>
              </CardHeader>
              <CardContent className="space-y-3">
                <p className="text-sm text-slate-600">{job.description}</p>
                {recommendation && (
                  <div className="space-y-1.5 rounded-md border border-emerald-200 bg-emerald-50/60 p-3">
                    <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs">
                      <span className="font-semibold text-emerald-800">AI match {recommendation.ai_match_score.toFixed(1)}%</span>
                      <span>Skills {recommendation.skill_match_score.toFixed(1)}%</span>
                      <span>Experience {recommendation.experience_score.toFixed(1)}%</span>
                      <span>Education {recommendation.education_score.toFixed(1)}%</span>
                    </div>
                    <p className="text-xs text-slate-700">{recommendation.ai_summary}</p>
                  </div>
                )}
                <div className="flex flex-wrap gap-1.5">
                  {job.required_skills.map((s) => (
                    <Badge key={s} variant="secondary" className="text-xs">{s}</Badge>
                  ))}
                  {job.preferred_skills.map((s) => (
                    <Badge key={s} variant="outline" className="text-xs">{s}</Badge>
                  ))}
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>
    </div>
  );
}
