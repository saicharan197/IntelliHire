import { useEffect, useState } from "react";
import { Trash2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ApiErrorAlert, LoadingState } from "@/components/ui/api-feedback";
import { apiRequest } from "@/lib/api";
import { formatDate, scoreColorClass, stageBadgeClass } from "@/lib/utils";
import type { Application } from "@/types";

export function MyApplicationsPage() {
  const [applications, setApplications] = useState<Application[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [withdrawingId, setWithdrawingId] = useState<string | null>(null);

  const loadApplications = async () => {
    setError("");
    try {
      setApplications(await apiRequest<Application[]>("/applications/me"));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load applications.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadApplications();
  }, []);

  const handleWithdraw = async (applicationId: string) => {
    setError("");
    setWithdrawingId(applicationId);
    try {
      await apiRequest(`/applications/${applicationId}`, { method: "DELETE" });
      await loadApplications();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to withdraw application.");
    } finally {
      setWithdrawingId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">My Applications</h1>
        <p className="text-sm text-muted-foreground">Track your recruitment pipeline status and skill alignment.</p>
      </div>

      {error && <ApiErrorAlert message={error} onRetry={() => void loadApplications()} />}

      <div className="grid gap-4">
        {loading ? <Card><CardContent><LoadingState label="Loading applications..." /></CardContent></Card> : applications.length === 0 ? (
          <Card>
            <CardContent className="py-10 text-center text-sm text-muted-foreground">
              You have not applied to any roles yet.
            </CardContent>
          </Card>
        ) : (
          applications.map((app) => (
            <Card key={app.id}>
              <CardHeader className="pb-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <CardTitle className="text-base">{app.job_title}</CardTitle>
                    <p className="text-xs text-muted-foreground mt-0.5">
                      {app.job_department} • {app.job_location} • Applied {formatDate(app.applied_at)}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge className={scoreColorClass(app.ai_match_score)}>
                      {app.ai_match_score.toFixed(1)}% Match
                    </Badge>
                    <Badge className={stageBadgeClass(app.stage)}>{app.stage}</Badge>
                    {["applied", "screening"].includes(app.stage) && (
                      <Button size="sm" variant="outline" onClick={() => void handleWithdraw(app.id)} disabled={withdrawingId === app.id}>
                        <Trash2 className="mr-1 h-3.5 w-3.5" />
                        {withdrawingId === app.id ? "Withdrawing..." : "Withdraw"}
                      </Button>
                    )}
                  </div>
                </div>
              </CardHeader>
              <CardContent className="space-y-2 text-xs">
                {app.ai_summary && <p className="text-slate-600">{app.ai_summary}</p>}
                <div className="flex flex-wrap gap-x-4 gap-y-1 text-muted-foreground">
                  <span>Semantic {app.semantic_similarity_score.toFixed(1)}%</span>
                  <span>Skills {app.skill_match_score.toFixed(1)}%</span>
                  <span>Experience {app.experience_score.toFixed(1)}%</span>
                  <span>Education {app.education_score.toFixed(1)}%</span>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {app.matched_skills.map((s) => (
                    <Badge key={s} className="bg-emerald-50 text-emerald-700 border-emerald-200">{s}</Badge>
                  ))}
                  {app.missing_skills.map((s) => (
                    <Badge key={`missing-${s}`} className="bg-rose-50 text-rose-700 border-rose-200">Missing: {s}</Badge>
                  ))}
                </div>
              </CardContent>
            </Card>
          ))
        )}
      </div>
    </div>
  );
}
