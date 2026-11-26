# 06 — Technology Stack

| Area | Choice | Why | Alternatives |
|---|---|---|---|
| Frontend | **Next.js (React) + TypeScript** | File-based routing, SSR for dashboards, huge ecosystem | Vite + React |
| UI | Tailwind + shadcn/ui | Fast to build, accessible primitives | MUI, Chakra |
| Backend | **Python + FastAPI** | The whole AI ecosystem is Python; async; Pydantic validation; automatic OpenAPI | Flask, Django |
| Validation / contracts | **Pydantic v2** | The same models serve as API schemas, LLM structured outputs and graph state | — |
| Agent orchestration | **LangGraph** | Stateful graphs with loops, conditional edges, checkpoints and `interrupt()` for human-in-the-loop | CrewAI, plain Python |
| LLM building blocks | **LangChain** | Model wrappers, prompt templates, `with_structured_output`, retrievers | LlamaIndex |
| LLM providers | **Gemini, Mistral, OpenRouter** (v1 also mentioned Groq) | Generous free tiers / low cost; OpenRouter exposes many models behind one key; swappable through config | Groq, OpenAI, Anthropic |
| Embeddings | **`all-MiniLM-L6-v2` via fastembed (ONNX)** ([ADR 0006](decisions/0006-fastembed-embeddings.md)) | Free, local, CPU-fast, no PyTorch | sentence-transformers, Gemini / OpenAI embedding APIs |
| Vector DB | **pgvector** in the main Postgres ([ADR 0003](decisions/0003-database.md)) | One store, one transaction for an item and its vector | ChromaDB, FAISS |
| Primary DB | **PostgreSQL** (Supabase for hosting) | See [ADR 0003](decisions/0003-database.md) | MongoDB |
| PDF / DOCX parsing | **PyMuPDF**, **python-docx** | Fast and accurate; PyMuPDF gives block coordinates for column detection | pdfplumber, unstructured |
| Resume output | **python-docx** (DOCX), **ReportLab** (PDF) | Pure Python, full control over an ATS-safe layout | Typst / LaTeX (v1 idea), WeasyPrint |
| Streaming | Server-Sent Events | One-way progress updates, simpler than WebSockets | WebSockets |
| Testing | pytest, Playwright | Unit/integration tests plus browser E2E tests | — |
| Observability | LangSmith or structured logs | Traces each node's inputs/outputs/tokens | Langfuse |
| Automation (future) | **n8n** | Job alerts, auto-generation pipelines | Zapier |

## Python packages (expected)

```
fastapi uvicorn[standard] pydantic pydantic-settings
langgraph langchain langchain-google-genai langchain-mistralai langchain-openai  # OpenRouter is OpenAI-compatible
sentence-transformers chromadb
pymupdf python-docx reportlab
motor            # MongoDB async driver   (or: sqlalchemy asyncpg pgvector)
python-jose passlib[bcrypt]
pytest pytest-asyncio httpx
```

## Configuration

All settings come from environment variables (`pydantic-settings`), with an
`.env.example` committed:

```
LLM_PROVIDER_EXTRACT=gemini         # cheap/fast model for extraction nodes
LLM_PROVIDER_WRITE=mistral          # stronger model for writing
LLM_PROVIDER_VALIDATE=openrouter    # different model family for the fact validator
GEMINI_API_KEY=
MISTRAL_API_KEY=
OPENROUTER_API_KEY=
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
CHROMA_PATH=./data/chroma
DATABASE_URL=
ATS_TARGET_SCORE=80
MAX_REVISION_ROUNDS=3
```
