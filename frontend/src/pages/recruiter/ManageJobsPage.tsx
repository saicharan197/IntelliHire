import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Edit3, Plus, Trash2, Users } from "lucide-react";
import { JobFormModal } from "@/components/jobs/JobFormModal";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ApiErrorAlert, LoadingState } from "@/components/ui/api-feedback";
import { apiRequest } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import type { Job } from "@/types";

export function ManageJobsPage() {
  const { user } = useAuth();
  const [jobs, setJobs] = useState<Job[]>([]);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingJob, setEditingJob] = useState<Job | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [busyJobId, setBusyJobId] = useState<string | null>(null);

  const loadJobs = async () => {
    setError("");
    setLoading(true);
    const query = user?.role === "recruiter" ? "/jobs?mine_only=true" : "/jobs";
    try {
      setJobs(await apiRequest<Job[]>(query));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load jobs.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadJobs();
  }, []);

  const handleSave = async (payload: Record<string, unknown>) => {
    try {
      if (editingJob) {
        await apiRequest<Job>(`/jobs/${editingJob.id}`, {
          method: "PUT",
          body: JSON.stringify(payload),
        });
      } else {
        await apiRequest<Job>("/jobs", {
          method: "POST",
          body: JSON.stringify(payload),
        });
      }
      setEditingJob(null);
      await loadJobs();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to save job.");
      throw err;
    }
  };

  const handleStatusChange = async (jobId: string, status: string) => {
    setBusyJobId(jobId);
    setError("");
    try {
      await apiRequest(`/jobs/${jobId}/status`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      });
      await loadJobs();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to update job status.");
    } finally {
      setBusyJobId(null);
    }
  };

  const handleDelete = async (jobId: string) => {
    setBusyJobId(jobId);
    setError("");
    try {
      await apiRequest(`/jobs/${jobId}`, { method: "DELETE" });
      await loadJobs();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to delete job.");
    } finally {
      setBusyJobId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Job Requisitions</h1>
          <p className="text-sm text-muted-foreground">Create, publish, and inspect AI-ranked applicant pools.</p>
        </div>
        <Button
          onClick={() => {
            setEditingJob(null);
            setModalOpen(true);
          }}
        >
          <Plus className="h-4 w-4 mr-2" />
          New Job Posting
        </Button>
      </div>

      {error && <ApiErrorAlert message={error} onRetry={() => void loadJobs()} />}

      <div className="grid gap-4">
        {loading ? <Card><CardContent><LoadingState label="Loading job requisitions..." /></CardContent></Card> : jobs.length === 0 ? (
          <Card><CardContent className="py-8 text-center text-sm text-muted-foreground">No job requisitions found.</CardContent></Card>
        ) : jobs.map((job) => (
          <Card key={job.id}>
            <CardHeader className="pb-3">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <CardTitle className="text-lg">{job.title}</CardTitle>
                  <p className="text-xs text-muted-foreground mt-1">
                    {job.department} • {job.location} • {job.experience_min}–{job.experience_max} yrs exp
                    {job.salary_range ? ` • ${job.salary_range}` : ""}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <select
                    value={job.status}
                    onChange={(e) => handleStatusChange(job.id, e.target.value)}
                    disabled={busyJobId === job.id}
                    className="rounded-md border border-input bg-background px-2.5 py-1 text-xs capitalize"
                  >
                    <option value="open">Open</option>
                    <option value="draft">Draft</option>
                    <option value="paused">Paused</option>
                    <option value="closed">Closed</option>
                  </select>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => {
                      setEditingJob(job);
                      setModalOpen(true);
                    }}
                  >
                    <Edit3 className="h-3.5 w-3.5 mr-1" /> Edit
                  </Button>
                  <Button size="sm" variant="ghost" onClick={() => void handleDelete(job.id)} disabled={busyJobId === job.id}>
                    <Trash2 className="h-3.5 w-3.5 text-rose-600" />
                  </Button>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-3">
              <p className="text-sm text-slate-600 line-clamp-2">{job.description}</p>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex flex-wrap gap-1.5">
                  {job.required_skills.map((s) => (
                    <Badge key={s} variant="secondary" className="text-xs">
                      {s}
                    </Badge>
                  ))}
                </div>
                <Button size="sm" asChild>
                  <Link to={`/recruiter/jobs/${job.id}/candidates`}>
                    <Users className="h-3.5 w-3.5 mr-1.5" />
                    Ranked Candidates ({job.applicant_count})
                  </Link>
                </Button>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      <JobFormModal
        open={modalOpen}
        onOpenChange={setModalOpen}
        initialJob={editingJob}
        onSubmit={handleSave}
      />
    </div>
  );
}
