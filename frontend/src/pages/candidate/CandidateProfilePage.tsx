import React, { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { ApiErrorAlert } from "@/components/ui/api-feedback";
import { useAuth } from "@/context/AuthContext";
import { apiRequest } from "@/lib/api";

export function CandidateProfilePage() {
  const { user, refreshUser } = useAuth();
  const [phone, setPhone] = useState("");
  const [location, setLocation] = useState("");
  const [headline, setHeadline] = useState("");
  const [expYears, setExpYears] = useState("0");
  const [linkedinUrl, setLinkedinUrl] = useState("");
  const [portfolioUrl, setPortfolioUrl] = useState("");
  const [saved, setSaved] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const p = user?.candidate_profile;
    if (p) {
      setPhone(p.phone || "");
      setLocation(p.location || "");
      setHeadline(p.headline || "");
      setExpYears(String(p.total_experience_years ?? 0));
      setLinkedinUrl(p.linkedin_url || "");
      setPortfolioUrl(p.portfolio_url || "");
    }
  }, [user]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaved(false);
    setError("");
    const experience = Number(expYears);
    if (!Number.isFinite(experience) || experience < 0 || experience > 60) {
      setError("Experience must be between 0 and 60 years.");
      return;
    }
    setSaving(true);
    try {
      await apiRequest("/candidates/me", {
        method: "PUT",
        body: JSON.stringify({
          phone: phone || null,
          location: location || null,
          headline: headline || null,
          total_experience_years: experience,
          linkedin_url: linkedinUrl || null,
          portfolio_url: portfolioUrl || null,
        }),
      });
      await refreshUser();
      setSaved(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to save profile.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Candidate Profile</h1>
        <p className="text-sm text-muted-foreground">Keep your contact and professional details current.</p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>{user?.full_name}</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4 text-sm">
            {error && <ApiErrorAlert message={error} />}
            {saved && (
              <div className="rounded-md bg-emerald-50 text-emerald-700 p-2.5 text-xs">
                Profile updated successfully.
              </div>
            )}

            <div>
              <label className="text-xs font-medium">Professional Headline</label>
              <Input value={headline} onChange={(e) => setHeadline(e.target.value)} placeholder="e.g. Senior Python & FastAPI Engineer" />
            </div>

            <div className="grid sm:grid-cols-2 gap-3">
              <div>
                <label className="text-xs font-medium">Location</label>
                <Input value={location} onChange={(e) => setLocation(e.target.value)} placeholder="San Francisco, CA" />
              </div>
              <div>
                <label className="text-xs font-medium">Phone</label>
                <Input value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="+1-555-0142" />
              </div>
            </div>

            <div>
              <label className="text-xs font-medium">Total Experience (Years)</label>
                <Input type="number" step="0.5" min="0" max="60" value={expYears} onChange={(e) => setExpYears(e.target.value)} />
            </div>

            <div className="grid sm:grid-cols-2 gap-3">
              <div>
                <label className="text-xs font-medium">LinkedIn URL</label>
                <Input type="url" value={linkedinUrl} onChange={(e) => setLinkedinUrl(e.target.value)} />
              </div>
              <div>
                <label className="text-xs font-medium">Portfolio / GitHub URL</label>
                <Input type="url" value={portfolioUrl} onChange={(e) => setPortfolioUrl(e.target.value)} />
              </div>
            </div>

            <Button type="submit" disabled={saving}>{saving ? "Saving..." : "Save Profile"}</Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
