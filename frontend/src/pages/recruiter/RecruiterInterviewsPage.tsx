import React, { useEffect, useState } from "react";
import { Calendar, Star } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ApiErrorAlert, LoadingState } from "@/components/ui/api-feedback";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Textarea } from "@/components/ui/textarea";
import { apiRequest } from "@/lib/api";
import { formatDateTime } from "@/lib/utils";
import type { Interview } from "@/types";

export function RecruiterInterviewsPage() {
  const [interviews, setInterviews] = useState<Interview[]>([]);
  const [editing, setEditing] = useState<Interview | null>(null);
  const [status, setStatus] = useState("completed");
  const [rating, setRating] = useState("5");
  const [feedback, setFeedback] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const loadInterviews = async () => {
    setError("");
    try {
      setInterviews(await apiRequest<Interview[]>("/interviews"));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load interviews.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadInterviews();
  }, []);

  const openFeedback = (iv: Interview) => {
    setEditing(iv);
    setStatus(iv.status === "scheduled" ? "completed" : iv.status);
    setRating(String(iv.rating || 5));
    setFeedback(iv.feedback || "");
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editing) return;
    setSaving(true);
    setError("");
    try {
      await apiRequest(`/interviews/${editing.id}`, {
        method: "PATCH",
        body: JSON.stringify({
          status,
          rating: Number(rating),
          feedback,
        }),
      });
      setEditing(null);
      await loadInterviews();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to save interview feedback.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Interview Management</h1>
        <p className="text-sm text-muted-foreground">Track scheduled rounds, update outcomes, and record interviewer scorecards.</p>
      </div>

      {error && <ApiErrorAlert message={error} onRetry={() => void loadInterviews()} />}

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Calendar className="h-4 w-4 text-primary" />
            All Interviews ({interviews.length})
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          {loading ? <LoadingState label="Loading interviews..." /> : interviews.length === 0 ? (
            <p className="text-sm text-muted-foreground">No interviews scheduled yet.</p>
          ) : (
            interviews.map((iv) => (
              <div key={iv.id} className="rounded-lg border p-4 flex flex-wrap items-start justify-between gap-4">
                <div className="space-y-1">
                  <div className="font-semibold text-sm">
                    {iv.candidate_name} — <span className="text-primary">{iv.job_title}</span>
                  </div>
                  <div className="text-xs text-muted-foreground">
                    Interviewer: {iv.interviewer_name} • {formatDateTime(iv.scheduled_at)} ({iv.duration_minutes} mins)
                  </div>
                  {iv.meeting_link && (
                    <a
                      href={iv.meeting_link}
                      target="_blank"
                      rel="noreferrer"
                      className="text-xs text-primary hover:underline block"
                    >
                      {iv.meeting_link}
                    </a>
                  )}
                  {iv.feedback && (
                    <p className="text-xs text-slate-700 bg-slate-50 rounded p-2 mt-2 border">{iv.feedback}</p>
                  )}
                </div>

                <div className="flex items-center gap-2">
                  {iv.rating && (
                    <Badge variant="secondary" className="flex items-center gap-1">
                      <Star className="h-3 w-3 fill-amber-400 text-amber-500" /> {iv.rating}/5
                    </Badge>
                  )}
                  <Badge variant="outline" className="capitalize">
                    {iv.status}
                  </Badge>
                  <Button size="sm" variant="outline" onClick={() => openFeedback(iv)}>
                    Update / Feedback
                  </Button>
                </div>
              </div>
            ))
          )}
        </CardContent>
      </Card>

      <Dialog open={Boolean(editing)} onOpenChange={(o) => !o && setEditing(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Interview Outcome & Feedback</DialogTitle>
          </DialogHeader>
          <form onSubmit={handleSave} className="space-y-3 text-sm">
            <div>
              <label className="text-xs font-medium">Status</label>
              <select
                value={status}
                onChange={(e) => setStatus(e.target.value)}
                className="flex h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
              >
                <option value="scheduled">Scheduled</option>
                <option value="completed">Completed</option>
                <option value="rescheduled">Rescheduled</option>
                <option value="cancelled">Cancelled</option>
              </select>
            </div>
            <div>
              <label className="text-xs font-medium">Rating (1–5)</label>
              <select
                value={rating}
                onChange={(e) => setRating(e.target.value)}
                className="flex h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
              >
                {[5, 4, 3, 2, 1].map((n) => (
                  <option key={n} value={n}>{n} / 5</option>
                ))}
              </select>
            </div>
            <div>
              <label className="text-xs font-medium">Feedback Notes</label>
              <Textarea rows={4} value={feedback} onChange={(e) => setFeedback(e.target.value)} />
            </div>
            <div className="flex justify-end gap-2">
              <Button type="button" variant="outline" onClick={() => setEditing(null)}>Cancel</Button>
              <Button type="submit" disabled={saving}>{saving ? "Saving..." : "Save Evaluation"}</Button>
            </div>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  );
}
