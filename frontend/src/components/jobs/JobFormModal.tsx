import React, { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import type { Job } from "@/types";

interface JobFormModalProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  initialJob?: Job | null;
  onSubmit: (payload: Record<string, unknown>) => Promise<void>;
}

export function JobFormModal({ open, onOpenChange, initialJob, onSubmit }: JobFormModalProps) {
  const [title, setTitle] = useState("");
  const [department, setDepartment] = useState("Engineering");
  const [location, setLocation] = useState("Remote");
  const [employmentType, setEmploymentType] = useState("full_time");
  const [expMin, setExpMin] = useState("2");
  const [expMax, setExpMax] = useState("6");
  const [salaryRange, setSalaryRange] = useState("");
  const [requiredSkills, setRequiredSkills] = useState("");
  const [preferredSkills, setPreferredSkills] = useState("");
  const [description, setDescription] = useState("");
  const [status, setStatus] = useState("open");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (initialJob) {
      setTitle(initialJob.title);
      setDepartment(initialJob.department);
      setLocation(initialJob.location);
      setEmploymentType(initialJob.employment_type);
      setExpMin(String(initialJob.experience_min));
      setExpMax(String(initialJob.experience_max));
      setSalaryRange(initialJob.salary_range || "");
      setRequiredSkills(initialJob.required_skills.join(", "));
      setPreferredSkills(initialJob.preferred_skills.join(", "));
      setDescription(initialJob.description);
      setStatus(initialJob.status);
    } else {
      setTitle("");
      setDepartment("Engineering");
      setLocation("Remote");
      setEmploymentType("full_time");
      setExpMin("2");
      setExpMax("6");
      setSalaryRange("");
      setRequiredSkills("");
      setPreferredSkills("");
      setDescription("");
      setStatus("open");
    }
    setError("");
  }, [initialJob, open]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const minimumExperience = Number(expMin);
    const maximumExperience = Number(expMax);
    if (!Number.isFinite(minimumExperience) || !Number.isFinite(maximumExperience) || maximumExperience < minimumExperience) {
      setError("Maximum experience must be greater than or equal to minimum experience.");
      return;
    }
    if (title.trim().length < 2 || department.trim().length < 2 || location.trim().length < 2) {
      setError("Enter a valid title, department, and location.");
      return;
    }
    setSubmitting(true);
    setError("");
    try {
      await onSubmit({
        title,
        department,
        location,
        employment_type: employmentType,
        experience_min: minimumExperience,
        experience_max: maximumExperience,
        salary_range: salaryRange || null,
        required_skills: requiredSkills
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
        preferred_skills: preferredSkills
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
        description,
        status,
      });
      onOpenChange(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save job");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <DialogTitle>{initialJob ? "Edit Job Posting" : "Create New Job Posting"}</DialogTitle>
        </DialogHeader>

        <form onSubmit={handleSubmit} className="space-y-4 text-sm">
          {error && <div role="alert" className="rounded-md bg-rose-50 text-rose-700 p-2.5 text-xs">{error}</div>}

          <div className="grid md:grid-cols-2 gap-3">
            <div>
              <label className="text-xs font-medium text-slate-700">Job Title *</label>
              <Input value={title} onChange={(e) => setTitle(e.target.value)} required placeholder="e.g. Senior FastAPI Engineer" />
            </div>
            <div>
              <label className="text-xs font-medium text-slate-700">Department *</label>
              <Input value={department} onChange={(e) => setDepartment(e.target.value)} required />
            </div>
          </div>

          <div className="grid md:grid-cols-3 gap-3">
            <div>
              <label className="text-xs font-medium text-slate-700">Location *</label>
              <Input value={location} onChange={(e) => setLocation(e.target.value)} required />
            </div>
            <div>
              <label className="text-xs font-medium text-slate-700">Employment Type</label>
              <select
                value={employmentType}
                onChange={(e) => setEmploymentType(e.target.value)}
                className="flex h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
              >
                <option value="full_time">Full Time</option>
                <option value="part_time">Part Time</option>
                <option value="contract">Contract</option>
                <option value="internship">Internship</option>
              </select>
            </div>
            <div>
              <label className="text-xs font-medium text-slate-700">Status</label>
              <select
                value={status}
                onChange={(e) => setStatus(e.target.value)}
                className="flex h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
              >
                <option value="open">Open</option>
                <option value="draft">Draft</option>
                <option value="paused">Paused</option>
                <option value="closed">Closed</option>
              </select>
            </div>
          </div>

          <div className="grid md:grid-cols-3 gap-3">
            <div>
              <label className="text-xs font-medium text-slate-700">Min Experience (yrs)</label>
              <Input type="number" step="0.5" min="0" value={expMin} onChange={(e) => setExpMin(e.target.value)} />
            </div>
            <div>
              <label className="text-xs font-medium text-slate-700">Max Experience (yrs)</label>
              <Input type="number" step="0.5" min="0" value={expMax} onChange={(e) => setExpMax(e.target.value)} />
            </div>
            <div>
              <label className="text-xs font-medium text-slate-700">Salary Range</label>
              <Input value={salaryRange} onChange={(e) => setSalaryRange(e.target.value)} placeholder="$140k - $175k" />
            </div>
          </div>

          <div>
            <label className="text-xs font-medium text-slate-700">Required Skills (comma-separated)</label>
            <Input
              value={requiredSkills}
              onChange={(e) => setRequiredSkills(e.target.value)}
              placeholder="python, fastapi, postgresql, docker"
            />
          </div>

          <div>
            <label className="text-xs font-medium text-slate-700">Preferred Skills (comma-separated)</label>
            <Input
              value={preferredSkills}
              onChange={(e) => setPreferredSkills(e.target.value)}
              placeholder="spacy, nlp, aws, react"
            />
          </div>

          <div>
            <label className="text-xs font-medium text-slate-700">Job Description *</label>
            <Textarea
              rows={4}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              required
              minLength={20}
              placeholder="Describe responsibilities, architecture, and impact..."
            />
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={submitting}>
              {submitting ? "Saving & Embedding..." : initialJob ? "Update Job" : "Publish Job"}
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}
