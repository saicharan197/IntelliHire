import React, { useState } from "react";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";

export function InterviewScheduleModal({
  open,
  onOpenChange,
  applicationId,
  candidateName,
  onScheduled,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  applicationId: string | null;
  candidateName?: string | null;
  onScheduled: (payload: Record<string, unknown>) => Promise<void>;
}) {
  const [interviewerName, setInterviewerName] = useState("");
  const [scheduledAt, setScheduledAt] = useState("");
  const [duration, setDuration] = useState("45");
  const [interviewType, setInterviewType] = useState("technical");
  const [meetingLink, setMeetingLink] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  if (!applicationId) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const scheduledDate = new Date(scheduledAt);
    const interviewDuration = Number(duration);
    if (Number.isNaN(scheduledDate.getTime()) || scheduledDate.getTime() <= Date.now()) {
      setError("Choose a future date and time.");
      return;
    }
    if (!Number.isInteger(interviewDuration) || interviewDuration < 15 || interviewDuration > 240) {
      setError("Interview duration must be between 15 and 240 minutes.");
      return;
    }
    if (interviewerName.trim().length < 2) {
      setError("Enter the interviewer's name.");
      return;
    }
    setSubmitting(true);
    setError("");
    try {
      await onScheduled({
        application_id: applicationId,
        interviewer_name: interviewerName.trim(),
        scheduled_at: scheduledDate.toISOString(),
        duration_minutes: interviewDuration,
        interview_type: interviewType,
        meeting_link: meetingLink || null,
      });
      onOpenChange(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to schedule interview");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Schedule Interview {candidateName ? `— ${candidateName}` : ""}</DialogTitle>
        </DialogHeader>

        <form onSubmit={handleSubmit} className="space-y-3 text-sm">
          {error && <div className="rounded-md bg-rose-50 text-rose-700 p-2 text-xs">{error}</div>}

          <div>
            <label className="text-xs font-medium">Interviewer Name *</label>
            <Input
              value={interviewerName}
              onChange={(e) => setInterviewerName(e.target.value)}
              required
              placeholder="e.g. Jordan Blake"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs font-medium">Date & Time *</label>
              <Input
                type="datetime-local"
                value={scheduledAt}
                onChange={(e) => setScheduledAt(e.target.value)}
                min={new Date(Date.now() - new Date().getTimezoneOffset() * 60_000).toISOString().slice(0, 16)}
                required
              />
            </div>
            <div>
              <label className="text-xs font-medium">Duration (minutes)</label>
              <Input type="number" min="15" max="240" step="1" value={duration} onChange={(e) => setDuration(e.target.value)} required />
            </div>
          </div>

          <div>
            <label className="text-xs font-medium">Interview Round</label>
            <select
              value={interviewType}
              onChange={(e) => setInterviewType(e.target.value)}
              className="flex h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
            >
              <option value="screening">Screening</option>
              <option value="technical">Technical</option>
              <option value="system_design">System Design</option>
              <option value="hr">HR / Culture</option>
              <option value="final">Final</option>
            </select>
          </div>

          <div>
            <label className="text-xs font-medium">Meeting Link</label>
            <Input type="url" value={meetingLink} onChange={(e) => setMeetingLink(e.target.value)} placeholder="https://..." />
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={submitting}>
              {submitting ? "Scheduling..." : "Confirm Interview"}
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}
