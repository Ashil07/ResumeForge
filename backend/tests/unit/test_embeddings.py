from app.db.tables import ProfileItemRow
from app.rag.chunking import chunk_text
from app.rag.embeddings import HashEmbedder, cosine


def test_hash_embedder_is_normalised_and_deterministic():
    e = HashEmbedder()
    a, b = e.embed(["Built a RAG chatbot", "Built a RAG chatbot"])
    assert len(a) == 384
    assert abs(cosine(a, a) - 1.0) < 1e-9
    assert a == b


def test_hash_embedder_overlap_ranks_higher():
    e = HashEmbedder()
    q, near, far = e.embed(["rag chatbot langchain", "built a rag chatbot with langchain", "sql"])
    assert cosine(q, near) > cosine(q, far)


def test_bullet_chunk_carries_parent_context_and_skills():
    parent = ProfileItemRow(
        id="proj_1", type="project", text="Study Buddy RAG assistant", skills=["ChromaDB"], data={}
    )
    bullet = ProfileItemRow(
        id="proj_1.b1",
        type="project_bullet",
        parent_id="proj_1",
        text="Cut lookup time by 60%",
        skills=[],
        data={},
    )
    text = chunk_text(bullet, parent)
    assert text.startswith("[Project: Study Buddy RAG assistant]")
    assert "Cut lookup time by 60%" in text and "Skills: ChromaDB" in text


def test_education_details_are_included():
    edu = ProfileItemRow(
        id="edu_1", type="education", text="B.Tech CS", skills=[], data={"details": ["CGPA 8.7"]}
    )
    assert chunk_text(edu) == "[Education] B.Tech CS CGPA 8.7"
