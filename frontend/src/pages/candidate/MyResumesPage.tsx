import React, { useEffect, useState } from "react";
import { FileText, RefreshCw, Trash2, Upload } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ApiErrorAlert, LoadingState } from "@/components/ui/api-feedback";
import { apiRequest } from "@/lib/api";
import { formatDateTime } from "@/lib/utils";
import type { Resume } from "@/types";

export function MyResumesPage() {
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [busyResumeId, setBusyResumeId] = useState<string | null>(null);

  const loadResumes = async () => {
    setError("");
    try {
      const data = await apiRequest<Resume[]>("/resumes/me");
      setResumes(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load resumes.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadResumes();
  }, []);

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.type !== "application/pdf" && !file.name.toLowerCase().endsWith(".pdf")) {
      setError("Choose a PDF file to upload.");
      e.target.value = "";
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      setError("Resume files must be 5 MB or smaller.");
      e.target.value = "";
      return;
    }
    setUploading(true);
    setError("");
    try {
      const formData = new FormData();
      formData.append("file", file);
      await apiRequest<Resume>("/resumes/upload?sync=true", {
        method: "POST",
        body: formData,
      });
      await loadResumes();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to upload resume");
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const handleReparse = async (id: string) => {
    setError("");
    setBusyResumeId(id);
    try {
      await apiRequest(`/resumes/${id}/reparse`, { method: "POST" });
      await loadResumes();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to re-parse resume.");
    } finally {
      setBusyResumeId(null);
    }
  };

  const handleDelete = async (id: string) => {
    setError("");
    setBusyResumeId(id);
    try {
      await apiRequest(`/resumes/${id}`, { method: "DELETE" });
      await loadResumes();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete resume");
    } finally {
      setBusyResumeId(null);
    }
  };

  const handleSetPrimary = async (id: string) => {
    setError("");
    setBusyResumeId(id);
    try {
      await apiRequest(`/resumes/${id}/primary`, { method: "PATCH" });
      await loadResumes();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to set primary resume.");
    } finally {
      setBusyResumeId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">My Resumes & AI Parsing</h1>
          <p className="text-sm text-muted-foreground">Upload a PDF resume to extract skills, experience, and semantic embeddings.</p>
        </div>
        <label className="inline-flex items-center gap-2 rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground cursor-pointer hover:bg-primary/90">
          <Upload className="h-4 w-4" />
          {uploading ? "Extracting & Parsing..." : "Upload PDF Resume"}
          <input type="file" accept=".pdf,application/pdf" className="hidden" onChange={handleUpload} disabled={uploading} />
        </label>
      </div>

      {error && <ApiErrorAlert message={error} onRetry={() => void loadResumes()} />}

      <div className="grid gap-4">
        {loading ? <Card><CardContent><LoadingState label="Loading resumes..." /></CardContent></Card> : resumes.length === 0 ? (
          <Card>
            <CardContent className="py-10 text-center text-sm text-muted-foreground">
              No resumes uploaded yet. Upload a PDF to run PyMuPDF + spaCy AI extraction.
            </CardContent>
          </Card>
        ) : (
          resumes.map((r) => (
            <Card key={r.id}>
              <CardHeader className="pb-3">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <CardTitle className="text-base flex items-center gap-2">
                    <FileText className="h-4 w-4 text-primary" />
                    {r.file_name}
                    {r.is_primary && <Badge variant="secondary">Primary</Badge>}
                    <Badge variant="outline" className="capitalize">{r.parsing_status}</Badge>
                  </CardTitle>
                  <div className="flex items-center gap-2">
                    {!r.is_primary && <Button size="sm" variant="outline" onClick={() => void handleSetPrimary(r.id)} disabled={busyResumeId === r.id}>
                      Set Primary
                    </Button>}
                    <Button size="sm" variant="outline" onClick={() => void handleReparse(r.id)} disabled={busyResumeId === r.id}>
                      <RefreshCw className={`h-3.5 w-3.5 mr-1 ${busyResumeId === r.id ? "animate-spin" : ""}`} /> Re-parse
                    </Button>
                    <Button size="sm" variant="ghost" onClick={() => void handleDelete(r.id)} disabled={busyResumeId === r.id}>
                      <Trash2 className="h-3.5 w-3.5 text-rose-600" />
                    </Button>
                  </div>
                </div>
                <p className="text-xs text-muted-foreground">
                  Uploaded {formatDateTime(r.uploaded_at)} • {(r.file_size_bytes / 1024).toFixed(1)} KB • Est. {r.estimated_experience_years} yrs experience
                </p>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                {r.parsing_error && (
                  <div className="rounded bg-rose-50 p-2 text-xs text-rose-700">{r.parsing_error}</div>
                )}

                {r.parsed_data?.name && (
                  <div className="text-xs text-slate-700">
                    <span className="font-medium text-muted-foreground">Parsed Candidate:</span>{" "}
                    <span className="font-semibold">{r.parsed_data.name}</span>
                    {r.parsed_data.email ? ` • ${r.parsed_data.email}` : ""}
                    {r.parsed_data.phone ? ` • ${r.parsed_data.phone}` : ""}
                  </div>
                )}

                <div>
                  <div className="text-xs font-medium text-muted-foreground mb-1.5">Extracted Skills</div>
                  <div className="flex flex-wrap gap-1.5">
                    {r.extracted_skills.map((s) => (
                      <Badge key={s} variant="secondary">{s}</Badge>
                    ))}
                  </div>
                </div>

                {r.parsed_data?.experience && r.parsed_data.experience.length > 0 && (
                  <div>
                    <div className="text-xs font-medium text-muted-foreground mb-1">Experience</div>
                    <ul className="list-disc pl-5 text-xs text-slate-700 space-y-0.5">
                      {r.parsed_data.experience.slice(0, 5).map((exp) => (
                        <li key={exp}>{exp}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {r.parsed_data?.education && r.parsed_data.education.length > 0 && (
                  <div>
                    <div className="text-xs font-medium text-muted-foreground mb-1">Education</div>
                    <ul className="list-disc pl-5 text-xs text-slate-700">
                      {r.parsed_data.education.map((ed) => (
                        <li key={ed}>{ed}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {r.parsed_data?.projects && r.parsed_data.projects.length > 0 && (
                  <div>
                    <div className="text-xs font-medium text-muted-foreground mb-1">Projects</div>
                    <ul className="list-disc pl-5 text-xs text-slate-700 space-y-0.5">
                      {r.parsed_data.projects.slice(0, 4).map((proj) => (
                        <li key={proj}>{proj}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {r.parsed_data?.certifications && r.parsed_data.certifications.length > 0 && (
                  <div>
                    <div className="text-xs font-medium text-muted-foreground mb-1">Certifications</div>
                    <div className="flex flex-wrap gap-1.5">
                      {r.parsed_data.certifications.map((cert) => (
                        <Badge key={cert} variant="outline" className="text-xs">{cert}</Badge>
                      ))}
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>
          ))
        )}
      </div>
    </div>
  );
}
