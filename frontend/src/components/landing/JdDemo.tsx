"use client";

import { JdHighlight, spansFor, type MarkInfo } from "@/components/JdHighlight";

import { useInView } from "./Reveal";

const JD = `AI Engineer Intern, Nimbus Labs

What you'll do
Build retrieval-augmented generation pipelines over customer documents and develop REST APIs in Python with FastAPI.

Requirements
Strong Python skills. Experience with LangChain or LangGraph. Understanding of embeddings and vector databases.

Nice to have
Docker, PostgreSQL. Exposure to AWS is a plus.`;

const INFO: Record<string, MarkInfo> = {
  rag: {
    name: "RAG",
    label: "matched",
    priority: "required",
    evidence: [{ evidence_id: "p1", snippet: "Study Buddy: built a RAG chatbot over 200+ course PDFs using LangChain and ChromaDB" }],
  },
  python: {
    name: "Python",
    label: "matched",
    priority: "required",
    evidence: [{ evidence_id: "s1", snippet: "Skill: Python, used in 3 projects" }],
  },
  fastapi: {
    name: "FastAPI",
    label: "matched",
    priority: "required",
    evidence: [{ evidence_id: "p2", snippet: "Study Buddy: wrote the FastAPI backend that served 150 students" }],
  },
  langchain: {
    name: "LangChain",
    label: "matched",
    priority: "required",
    evidence: [{ evidence_id: "p1", snippet: "Study Buddy: built a RAG chatbot using LangChain" }],
  },
  vectordb: {
    name: "Vector databases",
    label: "partial",
    priority: "required",
    evidence: [{ evidence_id: "p1", snippet: "Study Buddy mentions ChromaDB, a vector store, but not vector databases in general" }],
  },
  docker: {
    name: "Docker",
    label: "missing",
    priority: "preferred",
    question: "Have you used Docker in a project, internship or course? If yes, describe what you did.",
  },
  postgres: { name: "PostgreSQL", label: "partial", priority: "preferred", evidence: [{ evidence_id: "s2", snippet: "Skill: SQL (no PostgreSQL project yet)" }] },
  aws: { name: "AWS", label: "missing", priority: "preferred", question: "Have you used AWS? Only what you confirm is added." },
};

const SPANS = spansFor(JD, [
  { phrase: "retrieval-augmented generation", id: "rag" },
  { phrase: "Python with", id: "python" },
  { phrase: "FastAPI", id: "fastapi" },
  { phrase: "LangChain", id: "langchain" },
  { phrase: "vector databases", id: "vectordb" },
  { phrase: "Docker", id: "docker" },
  { phrase: "PostgreSQL", id: "postgres" },
  { phrase: "AWS", id: "aws" },
]).map((s) => (s.requirement_id === "python" ? { ...s, end: s.start + "Python".length } : s));

/** The marks sweep in like a highlighter pen when the section scrolls into view. */
export function JdDemo() {
  const { ref, inView } = useInView<HTMLDivElement>(25);
  return (
    <div ref={ref} className="hl-sweep" data-shown={inView ? "" : undefined}>
      <JdHighlight text={JD} spans={SPANS} info={INFO} staggerMs={110} />
    </div>
  );
}
