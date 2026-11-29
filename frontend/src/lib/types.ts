// Mirrors backend/app/models/profile.py — keep in sync (docs/04-data-model.md).

export type ItemType =
  | "education"
  | "skill"
  | "project"
  | "project_bullet"
  | "experience"
  | "experience_bullet"
  | "certification"
  | "achievement"
  | "hackathon"
  | "link";

export interface Link {
  label: string;
  url: string;
}

export interface PersonalInfo {
  name: string | null;
  email: string | null;
  phone: string | null;
  location: string | null;
  headline: string | null;
  links: Link[];
}

export interface ItemFields {
  text: string;
  data: Record<string, unknown>;
  skills: string[];
  start_date: string | null;
  end_date: string | null;
  position: number;
}

export interface ProfileItem extends ItemFields {
  id: string;
  type: ItemType;
  parent_id: string | null;
  source: "manual" | "import" | "gap_answer";
  created_at: string;
  updated_at: string;
}

export interface CareerProfile {
  personal: PersonalInfo;
  items: ProfileItem[];
}

export interface ProfileCompletion {
  percent: number;
  sections: Record<string, boolean>;
  missing: string[];
}

export interface DraftItem extends ItemFields {
  temp_id: string;
  parent_temp_id: string | null;
  type: ItemType;
}

export interface ProfileDraft {
  personal: PersonalInfo;
  items: DraftItem[];
  warnings: string[];
  sections_found: string[];
}

/** Top-level sections shown on the profile page, and the bullet type each one owns. */
export const SECTIONS: { type: ItemType; label: string; bullet?: ItemType }[] = [
  { type: "education", label: "Education" },
  { type: "skill", label: "Skills" },
  { type: "experience", label: "Experience & Internships", bullet: "experience_bullet" },
  { type: "project", label: "Projects", bullet: "project_bullet" },
  { type: "certification", label: "Certifications" },
  { type: "achievement", label: "Achievements" },
  { type: "hackathon", label: "Hackathons & Competitions" },
  { type: "link", label: "Other links" },
];

// --- Job analysis (backend/app/models/{jd,gaps,applications}.py) ---

export type GapLabel = "matched" | "partial" | "missing";

export interface Requirement {
  id: string;
  name: string;
  aliases: string[];
  priority: "required" | "preferred";
  category: "technical_skill" | "tool" | "qualification" | "experience" | "soft_skill" | "responsibility";
  weight: number;
}

export interface EvidenceHit {
  evidence_id: string;
  score: number;
  snippet: string;
  item_type: string;
  keyword_match: boolean;
}

export interface GapItem {
  requirement: Requirement;
  label: GapLabel;
  best_score: number;
  evidence: EvidenceHit[];
  question: string | null;
}

export interface AnalysisReport {
  jd: {
    analysis: {
      title: string;
      company: string | null;
      seniority: string;
      responsibilities: string[];
      keywords: string[];
    };
    requirements: Requirement[];
    method: "llm" | "rules";
    warnings: string[];
  };
  gaps: {
    items: GapItem[];
    fit_percent: number;
    matched: number;
    partial: number;
    missing: number;
    unembedded_items: number;
  };
}

export type ApplicationStatus = "draft" | "applied" | "interviewing" | "offer" | "rejected" | "withdrawn";

export interface ApplicationSummary {
  id: string;
  company: string | null;
  role: string | null;
  status: ApplicationStatus;
  created_at: string;
  analyzed_at: string | null;
  fit_percent: number | null;
}

export interface Application extends ApplicationSummary {
  jd_text: string;
  notes: string | null;
  analysis: AnalysisReport | null;
  /** Character spans of each requirement in jd_text, for the highlighter. */
  jd_mentions: { start: number; end: number; requirement_id: string }[];
}

// --- Generation runs (backend/app/models/{runs,resume}.py) ---

export type RunStatus = "running" | "needs_gap_answers" | "in_review" | "approved" | "failed";

export interface DraftBullet {
  id: string;
  text: string;
  evidence_ids: string[];
  requirements_covered: string[];
  origin: "ai" | "extractive" | "user_edit";
}

export interface ResumeDraft {
  name: string | null;
  contact: string[];
  summary: DraftBullet | null;
  skills: string[];
  sections: { name: string; entries: { item_id: string; title: string; dates: string | null; bullets: DraftBullet[] }[] }[];
}

export interface ClaimCheck {
  bullet_id: string;
  verdict: "supported" | "partially_supported" | "unsupported";
  unsupported_spans: string[];
  reason: string | null;
  layer: "rules" | "llm";
}

export interface ATSCheck {
  name: string;
  label: string;
  score: number | null;
  weight: number;
  details: Record<string, unknown>;
}

export interface GapQuestion {
  requirement_id: string;
  name: string;
  priority: string;
  question: string;
}

export interface RunView {
  id: string;
  application_id: string;
  status: RunStatus;
  ats_total: number | null;
  created_at: string;
  updated_at: string;
  pending: { type: "gap_questions"; questions: GapQuestion[] } | { type: "review"; ats_total: number; removed_bullets: number } | null;
  round: number;
  writer_method: "llm" | "extractive" | null;
  instructions: string[];
  plan_notes: string[];
  draft: ResumeDraft | null;
  validation: { checks: ClaimCheck[]; llm_judge_used: boolean } | null;
  ats: { total: number; checks: ATSCheck[]; missing_keywords: string[]; fixes: string[] } | null;
  removed_bullets: { bullet: DraftBullet; reason: string | null }[];
}

export interface RunSummary {
  id: string;
  status: RunStatus;
  ats_total: number | null;
  created_at: string;
}

// --- Resume versions (backend/app/models/versions.py) ---

export interface VersionSummary {
  id: string;
  application_id: string;
  run_id: string | null;
  parent_version_id: string | null;
  revision: number;
  origin: "approved_run" | "user_edit";
  created_at: string;
  exported_at: string | null;
  ats_total: number | null;
}

export interface Version extends VersionSummary {
  draft: ResumeDraft;
  validation: { checks: ClaimCheck[] } | null;
  ats: RunView["ats"];
  profile_changed_since: boolean;
}

export interface VersionDiff {
  from_revision: number;
  to_revision: number;
  bullets: { bullet_id: string; change: "added" | "removed" | "changed"; before: string | null; after: string | null }[];
}
