# Components

One page per component. Each page follows the same template:
**What it does → Inputs/Outputs → How it works → Key decisions → Edge cases → How to test.**

| Component | Feature | Build phase | Page |
|---|---|---|---|
| Master Career Profile | A | 1 | [career-profile.md](career-profile.md) |
| Resume Parser (import) | A | 1 | [resume-parser.md](resume-parser.md) |
| JD Intelligence (Analyzer + Requirement Extractor) | B | 2 | [jd-intelligence.md](jd-intelligence.md) |
| Knowledge Base, Evidence Retriever & Gap Analyzer | C | 2 | [evidence-retrieval.md](evidence-retrieval.md) |
| Resume Planner, Writer & Critic | D | 3 | [resume-generation.md](resume-generation.md) |
| Fact Validator | D | 3 | [fact-validator.md](fact-validator.md) |
| ATS Scorer | F | 4 | [../05-ats-scoring.md](../05-ats-scoring.md) |
| Human Review & Resume Studio | E | 4 | [resume-studio.md](resume-studio.md) |
| Renderer & Export | — | 4 | [renderer-export.md](renderer-export.md) |
| Version Management & Application History | G | 4 | [version-management.md](version-management.md) |
| Frontend | — | 1–4 | [frontend.md](frontend.md) |

The orchestrator that wires these together is described in
[../03-agent-workflow.md](../03-agent-workflow.md).
