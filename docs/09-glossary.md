# 09 — Glossary

Plain-language definitions of the terms used throughout these docs.

**Agent / node** — One step in the AI pipeline with a single job (e.g. "extract
requirements", "validate facts"). Some nodes call an LLM, some are plain Python.
In LangGraph each agent is a *node* in a graph.

**Agentic AI** — Instead of one big prompt, the work is split across several
specialised agents that pass structured data to each other, can loop, and can
pause for a human. Easier to debug, test and control than a single LLM call.

**ATS (Applicant Tracking System)** — Software companies use to receive, parse
and filter resumes (Workday, Greenhouse, Lever, Taleo…). Each one works
differently, which is why ResumeForge's score is an *estimate*.

**ATS compatibility score** — ResumeForge's 0–100 estimate of how well a resume
matches a job and how parseable it is. Always shown with a breakdown. See
[05-ats-scoring.md](05-ats-scoring.md).

**Chunk** — A small piece of text (e.g. one project bullet) that gets embedded
and stored in the vector database. Small, self-contained chunks retrieve better
than whole documents.

**Claim** — Any factual statement in a generated resume ("Built a RAG pipeline
serving 500 users"). Every claim must be backed by evidence.

**Cosine similarity** — The standard way to compare two embeddings: 1.0 means
same direction (same meaning), 0 means unrelated.

**Critic agent** — Reviews a draft for quality and relevance (weak verbs, no
metrics, irrelevant content, too long) and sends feedback to the writer.

**Embedding** — A list of numbers (a vector, e.g. 384 floats) that represents
the *meaning* of a text. Texts with similar meaning have nearby vectors, so
"built REST APIs with FastAPI" lands close to "backend API development".

**Evidence** — An item from the Master Career Profile (a project, a bullet, a
skill, a certification) that supports a claim. Identified by an `evidence_id`.

**Evidence ID / provenance** — The link from a resume bullet back to the profile
item(s) it came from. This is how the truthfulness guard is enforced.

**Fact Validator** — The node that checks each claim against its evidence and
flags anything unsupported (invented tools, inflated numbers, wrong dates).

**Gap analysis** — Labelling each job requirement as *Matched*, *Partial* or
*Missing* based on retrieved evidence.

**Hallucination** — When an LLM states something that isn't true or isn't in its
input. In this project: any claim not supported by the profile.

**Human-in-the-loop (HITL)** — The workflow deliberately pauses for the user to
answer gap questions or approve/edit the draft. LangGraph supports this with
*interrupts* and *checkpoints*.

**Interrupt / checkpoint (LangGraph)** — A checkpoint saves the graph's state
after each node; an interrupt pauses execution until the user responds, then
resumes from the saved state.

**JD** — Job description.

**Keyword stuffing** — Repeating keywords unnaturally to game an ATS. Penalised
by ResumeForge's score.

**LangChain** — Python library of building blocks for LLM apps (model wrappers,
prompts, output parsers, retrievers).

**LangGraph** — Library built on LangChain for stateful, multi-step agent
workflows defined as a graph with loops, branches, checkpoints and interrupts.

**LLM** — Large Language Model (Gemini, Mistral, etc.).

**Master Career Profile** — The single source of truth about the candidate.
Tailoring never modifies it; only the user (or user-confirmed answers) can.

**Parseability** — Whether text and sections can be read back correctly from the
exported PDF/DOCX — a proxy for whether a real ATS can read it.

**RAG (Retrieval-Augmented Generation)** — Before the LLM writes, retrieve
relevant facts from a knowledge base and put them in the prompt, so the model
writes from real data instead of memory/imagination.

**Re-ranking** — A second, more careful scoring pass over the top retrieved
results to improve ordering.

**Resume version** — A tailored resume generated for one specific application.
Immutable once exported; edits create a new revision.

**Sentence-Transformers** — Python library of open-source embedding models (e.g.
`all-MiniLM-L6-v2`) that run locally, no API cost.

**State (graph state)** — The shared typed object every LangGraph node reads from
and writes to (profile, JD analysis, evidence, draft, scores…).

**Structured output** — Forcing the LLM to return JSON matching a schema
(Pydantic model) instead of free text, so the next node can rely on it.

**Synonym normalisation** — Mapping variants to one canonical skill ("JS",
"Javascript", "ECMAScript" → `javascript`) before matching.

**Vector database** — Stores embeddings and finds the nearest ones to a query
fast (ChromaDB, FAISS, pgvector).
