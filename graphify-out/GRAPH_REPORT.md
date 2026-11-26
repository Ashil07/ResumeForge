# Graph Report - docs  (2026-11-26)

## Corpus Check
- Corpus is ~11,436 words - fits in a single context window. You may not need a graph.

## Summary
- 315 nodes · 597 edges · 25 communities (21 shown, 4 thin omitted)
- Extraction: 81% EXTRACTED · 19% INFERRED · 0% AMBIGUOUS · INFERRED: 111 edges (avg confidence: 0.88)
- Token cost: 313,912 input · 0 output

## Community Hubs (Navigation)
- System Architecture Layers
- LangGraph Tailoring Nodes
- Data Contracts & Collections
- ATS Scoring Checks
- Product Overview & Pages
- JD Analysis & Retrieval
- Parsing, Rendering & Export
- Gap Analysis & Frontend
- Fact Validation & Critique
- Database & Stack Choices
- Proposal v1 to v2
- Merged Agent Roster
- Truthfulness Guarantee
- Career Profile Knowledge Base
- Resume Planning & Writing
- ADRs & PDF Output
- Deterministic ATS Decision
- Resume Studio Review
- Core Agentic Workflow
- Evidence IDs & Profile Snapshots
- Version Management
- JD Analyzer Agent
- ATS Definition
- Requirement Extractor
- Resume Planner

## God Nodes (most connected - your core abstractions)
1. `04 Data Model & Agent Contracts` - 31 edges
2. `TailoringState` - 28 edges
3. `03 Agent Workflow (LangGraph)` - 23 edges
4. `02 Architecture` - 22 edges
5. `06 Technology Stack` - 18 edges
6. `09 Glossary` - 17 edges
7. `01 Overview` - 16 edges
8. `ADR 0001: Scope change from proposal v1 to brief v2` - 14 edges
9. `05 ATS Compatibility Scoring` - 13 edges
10. `Components Index` - 13 edges

## Surprising Connections (you probably didn't know these)
- `evidence_id` --semantically_similar_to--> `Truthfulness Guard (No Fake Content)`  [INFERRED] [semantically similar]
  decisions/0004-evidence-ids.md → proposal/ResumeForge_Project_Proposal_v1.pdf
- `ADR 0001: Scope change from proposal v1 to brief v2` --references--> `Self-Improving Agent Loop (write-check-improve)`  [EXTRACTED]
  decisions/0001-v1-to-v2-scope.md → proposal/ResumeForge_Project_Proposal_v1.pdf
- `ADR 0001: Scope change from proposal v1 to brief v2` --references--> `Smart Gap Questions`  [EXTRACTED]
  decisions/0001-v1-to-v2-scope.md → proposal/ResumeForge_Project_Proposal_v1.pdf
- `Deterministic ATS Scoring` --implements--> `ATS Scoring Method (Keyword 35%, Semantic 20%, Parseability 15%, Structure 15%, Bullet Quality 10%, Stuffing 5%)`  [INFERRED]
  decisions/0005-deterministic-ats-score.md → proposal/ResumeForge_Project_Proposal_v1.pdf
- `ADR 0001: Scope change from proposal v1 to brief v2` --references--> `Anti Keyword-Stuffing`  [EXTRACTED]
  decisions/0001-v1-to-v2-scope.md → proposal/ResumeForge_Project_Proposal_v1.pdf

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Truthfulness Enforcement (no invented claims)** — 01_overview_no_invention_rule, 01_overview_evidence_ids, 04_data_model_bullet, 03_agent_workflow_fact_validator, 03_agent_workflow_ask_user_gaps, 05_ats_scoring_loop_interaction [INFERRED 0.95]
- **Six-Check ATS Compatibility Score** — 05_ats_scoring_ats_compatibility_score, 05_ats_scoring_keyword_skill_match, 05_ats_scoring_semantic_relevance, 05_ats_scoring_parseability, 05_ats_scoring_structure_format, 05_ats_scoring_bullet_quality, 05_ats_scoring_keyword_stuffing_guard [EXTRACTED 1.00]
- **Write-Critique-Validate-Score Revision Loop** — 03_agent_workflow_resume_writer, 03_agent_workflow_critic, 03_agent_workflow_fact_validator, 03_agent_workflow_ats_scorer, 03_agent_workflow_route_after_scoring [EXTRACTED 1.00]
- **Tailoring agent pipeline (nodes 1-8)** — components_jd_intelligence_jd_analyzer, components_jd_intelligence_requirement_extractor, components_evidence_retrieval_evidence_retriever, components_evidence_retrieval_gap_analyzer, components_resume_generation_resume_planner, components_resume_generation_resume_writer, components_resume_generation_critic, components_fact_validator_fact_validator [INFERRED 0.85]
- **Evidence provenance chain (evidence_id from profile to draft to validation)** — components_career_profile_evidence_id, components_evidence_retrieval_evidencehit, components_resume_generation_resumedraft, components_fact_validator_validationreport, components_resume_studio_bullet_blocks [INFERRED 0.85]
- **Revision feedback loop (critique, validation, ATS fixes into writer)** — components_resume_generation_resume_writer, components_resume_generation_critic, components_fact_validator_fact_validator, components_readme_ats_scorer, components_resume_generation_revision_rounds [EXTRACTED 1.00]
- **v2 LangGraph Agent Roster (Feature D)** — proposal_project_brief_jd_analyzer, proposal_project_brief_requirement_extractor, proposal_project_brief_evidence_retriever, proposal_project_brief_resume_planner, proposal_project_brief_resume_writer, proposal_project_brief_critic_agent, proposal_project_brief_fact_validator, proposal_project_brief_human_review [EXTRACTED 1.00]
- **Structural Anti-Hallucination Guarantee** — proposal_project_brief_never_invent_qualifications, decisions_0004_evidence_ids_evidence_id, decisions_0004_evidence_ids_bullet_schema, proposal_project_brief_fact_validator, decisions_0004_evidence_ids_unsupported_bullet_export_block, decisions_0004_evidence_ids_agents_never_write_profile [INFERRED 0.85]
- **v1 Features Kept in v2** — proposal_resumeforge_project_proposal_v1_smart_gap_questions, proposal_resumeforge_project_proposal_v1_self_improving_agent_loop, proposal_resumeforge_project_proposal_v1_ats_scoring_method, proposal_resumeforge_project_proposal_v1_real_parseability_test, proposal_resumeforge_project_proposal_v1_anti_keyword_stuffing [EXTRACTED 1.00]

## Communities (25 total, 4 thin omitted)

### Community 0 - "System Architecture Layers"
Cohesion: 0.06
Nodes (41): Agent Nodes Layer, API Routes Layer (FastAPI), 02 Architecture, File Storage (uploads + exports), Knowledge Base (ChromaDB Vector DB), LangGraph Checkpoints Store, LangGraph Orchestrator, Observability (+33 more)

### Community 1 - "LangGraph Tailoring Nodes"
Cohesion: 0.14
Nodes (36): ask_user_gaps (interrupt), ats_scorer, critic, 03 Agent Workflow (LangGraph), evidence_retriever, fact_validator, Failure Handling, gap_analyzer (+28 more)

### Community 2 - "Data Contracts & Collections"
Cohesion: 0.13
Nodes (25): applications collection, ATSCheck, ATSReport, career_profiles collection, CareerProfile, ChromaDB profile_items collection, ClaimCheck, Critique (+17 more)

### Community 3 - "ATS Scoring Checks"
Cohesion: 0.13
Nodes (17): 05 ATS Compatibility Scoring, Parseability (15%), Structure & Format (15%), Worked Scoring Example (AI Engineer Intern), Agentic AI, Chunk, Cosine Similarity, 09 Glossary (+9 more)

### Community 4 - "Product Overview & Pages"
Cohesion: 0.16
Nodes (17): Application History Page, ATS Analysis Page, Dashboard Page, 01 Overview, Evidence IDs, Goals, Job Analysis Page, My Career Profile Page (+9 more)

### Community 5 - "JD Analysis & Retrieval"
Cohesion: 0.15
Nodes (10): source: gap_answer tag, Cross-encoder re-rank (ms-marco-MiniLM-L-6-v2), Evidence Retriever (node 3), Gap answers become new evidence, jd_analyzer (node 1), Golden set of ~20 JDs (recall >=90%), JD Intelligence (Feature B), JDAnalysis (+2 more)

### Community 6 - "Parsing, Rendering & Export"
Cohesion: 0.19
Nodes (12): Parseability check (PyMuPDF re-extraction), Decision 0002: PDF generation, DOCX rendering via python-docx, Renderer & Export, PDF rendering via ReportLab, ResumeDraft, PyMuPDF (fitz), python-docx (+4 more)

### Community 7 - "Gap Analysis & Frontend"
Cohesion: 0.18
Nodes (13): Profile completion percentage, EvidenceHit, Gap Analyzer (node 4), Gap questions, Matched / Partial / Missing labels, Live agent timeline, ATS Analysis page, Dashboard page (/) (+5 more)

### Community 8 - "Fact Validation & Critique"
Cohesion: 0.22
Nodes (9): Adversarial eval set (>=95% catch, <10% false alarms), Fact Validator, ValidationReport, Components Index, Orchestrator (agent workflow), Critic (node 8), Critique, Revision rounds (critique + validation + ats.fixes) (+1 more)

### Community 9 - "Database & Stack Choices"
Cohesion: 0.22
Nodes (10): Typst / LaTeX (rejected PDF renderer), ADR 0003: Primary database MongoDB vs PostgreSQL (Open), ChromaDB, LangGraph Checkpointer (MongoDBSaver / PostgresSaver), MongoDB, pgvector, PostgreSQL / Supabase, RAG Evidence Retrieval (+2 more)

### Community 10 - "Proposal v1 to v2"
Cohesion: 0.29
Nodes (7): ADR 0001: Scope change from proposal v1 to brief v2, Application Pages (Dashboard, Profile, Job Analysis, Resume Studio, ATS Analysis, History), ResumeForge Project Brief (v2), 4-Phase Roadmap (Foundation, Intelligence, Agentic, Productisation), ATS Scoring Method (Keyword 35%, Semantic 20%, Parseability 15%, Structure 15%, Bullet Quality 10%, Stuffing 5%), ResumeForge Project Proposal v1 (18-10-2026), 7 Development Phases (~10 weeks, MVP = phases 1-5)

### Community 11 - "Merged Agent Roster"
Cohesion: 0.22
Nodes (9): Merged Agent Roster (v1 + v2), Resume Upload as Profile Import, Evidence Retriever, Human Review, Master Career Profile, Career Knowledge Base (RAG), Chat Assistant (Human-in-the-Loop), Gap Analysis Agent (+1 more)

### Community 12 - "Truthfulness Guarantee"
Cohesion: 0.24
Nodes (6): ADR 0004: Every generated bullet must carry evidence IDs, Bullet Schema (evidence_ids required, min 1), evidence_id, AI Career Intelligence Platform, Fact Validator, Resume Version Management

### Community 13 - "Career Profile Knowledge Base"
Cohesion: 0.29
Nodes (5): Master Career Profile (Feature A), user_id query scoping (cross-user leakage test), all-MiniLM-L6-v2 embedding model, ChromaDB, Knowledge Base (RAG)

### Community 14 - "Resume Planning & Writing"
Cohesion: 0.29
Nodes (5): Skills synonym map (skills_synonyms.yaml), Bullet budget, Resume Planner (node 6), Resume Writer (node 7), ResumePlan

### Community 15 - "ADRs & PDF Output"
Cohesion: 0.29
Nodes (7): ADR 0002: Use ReportLab for PDF output, python-docx, ReportLab (platypus flowables), ResumeDraft, ADR Template (Status, Context, Decision, Consequences), Architecture Decision Records (index), Resume Renderer (ATS-friendly template)

### Community 16 - "Deterministic ATS Decision"
Cohesion: 0.29
Nodes (6): ADR 0005: Compute the ATS score in code, not with an LLM, ATS Analysis (estimated compatibility score), Critic Agent, Resume Writer, ATS Checker Agent, Resume Writer Agent

### Community 17 - "Resume Studio Review"
Cohesion: 0.33
Nodes (4): Unsupported bullet removal at max rounds, Resume Studio page (/studio/[applicationId]), human_review graph interrupt, Human Review & Resume Studio (Feature E)

### Community 18 - "Core Agentic Workflow"
Cohesion: 0.33
Nodes (5): Agentic Resume Generation (LangGraph pipeline), Core Workflow (Profile -> JD Analysis -> RAG -> Agentic Generation -> Review & Export), Human-in-the-loop Editing, Job Description Intelligence, Agent Orchestrator (LangGraph)

### Community 19 - "Evidence IDs & Profile Snapshots"
Cohesion: 0.40
Nodes (4): CareerProfile object, evidence_id (stable item ID), ProfileDraft, profile_snapshot_hash

### Community 20 - "Version Management"
Cohesion: 0.50
Nodes (4): Application History page (/history), Application, Application status lifecycle, Version Management & Application History (Feature G)

## Ambiguous Edges - Review These
- `LangGraph Orchestrator` → `ADR 0003 Database Decision`  [AMBIGUOUS]
  04-data-model.md · relation: references

## Knowledge Gaps
- **38 isolated node(s):** `ResumeForge`, `Applicant Tracking System (ATS)`, `Goals`, `Planned Repository Layout`, `Failure Handling` (+33 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 53 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **4 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `04 Data Model & Agent Contracts` connect `Data Contracts & Collections` to `System Architecture Layers`, `LangGraph Tailoring Nodes`, `Product Overview & Pages`?**
  _High betweenness centrality (0.057) - this node is a cross-community bridge._
- **Are the 14 inferred relationships involving `TailoringState` (e.g. with `ask_user_gaps (interrupt)` and `ats_scorer`) actually correct?**
  _`TailoringState` has 14 INFERRED edges - model-reasoned connections that need verification._
- **What connects `ResumeForge`, `Applicant Tracking System (ATS)`, `Goals` to the rest of the system?**
  _38 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `System Architecture Layers` be split into smaller, more focused modules?**
  _Cohesion score 0.05660377358490566 - nodes in this community are weakly interconnected._
- **Why does `03 Agent Workflow (LangGraph)` connect `LangGraph Tailoring Nodes` to `Data Contracts & Collections`, `ATS Scoring Checks`, `Product Overview & Pages`?**
  _High betweenness centrality (0.051) - this node is a cross-community bridge._
- **Should `LangGraph Tailoring Nodes` be split into smaller, more focused modules?**
  _Cohesion score 0.1371794871794872 - nodes in this community are weakly interconnected._

### Low-confidence Hints
_AMBIGUOUS edges — the extractor was unsure. Verify before acting on these._

- **What is the exact relationship between `LangGraph Orchestrator` and `ADR 0003 Database Decision`?**
  _Edge tagged AMBIGUOUS (relation: references) - confidence is low._