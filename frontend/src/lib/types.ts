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
}
