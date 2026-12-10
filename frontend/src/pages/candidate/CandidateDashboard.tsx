import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Briefcase, Calendar, FileText, Sparkles } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ApiErrorAlert, LoadingState } from "@/components/ui/api-feedback";
import { apiRequest } from "@/lib/api";
import { formatDateTime, stageBadgeClass } from "@/lib/utils";
import type { Application, Interview, Resume } from "@/types";

export function CandidateDashboard() {
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [applications, setApplications] = useState<Application[]>([]);
  const [interviews, setInterviews] = useState<Interview[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadDashboard = async () => {
    setError("");
    try {
      const [rs, apps, ivs] = await Promise.all([
        apiRequest<Resume[]>("/resumes/me"),
        apiRequest<Application[]>("/applications/me"),
        apiRequest<Interview[]>("/interviews"),
      ]);
      setResumes(rs);
      setApplications(apps);
      setInterviews(ivs);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load candidate dashboard.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadDashboard();
  }, []);

  const primaryResume = resumes.find((r) => r.is_primary) || resumes[0];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Candidate Dashboard</h1>
          <p className="text-sm text-muted-foreground">Manage your AI-parsed resumes, applications, and upcoming interviews.</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" asChild>
            <Link to="/candidate/resumes">Upload Resume</Link>
          </Button>
          <Button asChild>
            <Link to="/candidate/jobs">
              Browse Open Jobs <ArrowRight className="h-4 w-4 ml-1.5" />
            </Link>
          </Button>
        </div>
      </div>

      {error && <ApiErrorAlert message={error} onRetry={() => void loadDashboard()} />}
      {loading && <LoadingState label="Loading candidate data..." />}

      <div className="grid gap-4 sm:grid-cols-3">
        <Card>
          <CardHeader className="pb-2 flex flex-row items-center justify-between space-y-0">
            <CardTitle className="text-xs font-medium text-muted-foreground">Parsed Resumes</CardTitle>
            <FileText className="h-4 w-4 text-primary" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{resumes.length}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2 flex flex-row items-center justify-between space-y-0">
            <CardTitle className="text-xs font-medium text-muted-foreground">Active Applications</CardTitle>
            <Briefcase className="h-4 w-4 text-primary" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{applications.length}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2 flex flex-row items-center justify-between space-y-0">
            <CardTitle className="text-xs font-medium text-muted-foreground">Scheduled Interviews</CardTitle>
            <Calendar className="h-4 w-4 text-primary" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {interviews.filter((i) => i.status === "scheduled").length}
            </div>
          </CardContent>
        </Card>
      </div>

      {primaryResume && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Sparkles className="h-4 w-4 text-primary" />
              Primary Resume AI Skill Profile — {primaryResume.file_name}
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            <div className="text-xs text-muted-foreground">
              Estimated Experience: <span className="font-medium text-slate-900">{primaryResume.estimated_experience_years} years</span>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {primaryResume.extracted_skills.map((skill) => (
                <Badge key={skill} variant="secondary">{skill}</Badge>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Recent Applications</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {applications.length === 0 ? (
              <p className="text-sm text-muted-foreground">You haven't applied to any jobs yet.</p>
            ) : (
              applications.slice(0, 5).map((app) => (
                <div key={app.id} className="flex items-center justify-between rounded-lg border p-3">
                  <div>
                    <div className="font-semibold text-sm">{app.job_title}</div>
                    <div className="text-xs text-muted-foreground">
                      {app.job_department} • {app.job_location}
                    </div>
                  </div>
                  <Badge className={stageBadgeClass(app.stage)}>{app.stage}</Badge>
                </div>
              ))
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Upcoming Interviews</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {interviews.length === 0 ? (
              <p className="text-sm text-muted-foreground">No interviews scheduled yet.</p>
            ) : (
              interviews.map((iv) => (
                <div key={iv.id} className="rounded-lg border p-3 space-y-1 text-sm">
                  <div className="font-semibold">{iv.job_title}</div>
                  <div className="text-xs text-muted-foreground">
                    {formatDateTime(iv.scheduled_at)} • {iv.interview_type.replace("_", " ")} with {iv.interviewer_name}
                  </div>
                  {iv.meeting_link && (
                    <a href={iv.meeting_link} target="_blank" rel="noreferrer" className="text-xs text-primary hover:underline">
                      Join Meeting Link
                    </a>
                  )}
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
