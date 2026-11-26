"""Build the text that gets embedded for each profile item.

Each item is one chunk. Bullets carry their parent's title so a bullet like
"Cut lookup time by 60%" still retrieves for "RAG" when its project is a RAG
chatbot (docs/components/evidence-retrieval.md, "contextualised chunk text").
"""

from app.db.tables import ProfileItemRow

LABEL = {
    "education": "Education",
    "skill": "Skill",
    "project": "Project",
    "project_bullet": "Project",
    "experience": "Experience",
    "experience_bullet": "Experience",
    "certification": "Certification",
    "achievement": "Achievement",
    "hackathon": "Hackathon",
    "link": "Link",
}


def chunk_text(item: ProfileItemRow, parent: ProfileItemRow | None = None) -> str:
    label = LABEL.get(item.type, item.type)
    head = f"[{label}: {parent.text}]" if parent is not None else f"[{label}]"
    parts = [head, item.text]
    details = item.data.get("details") if isinstance(item.data, dict) else None
    if isinstance(details, list):
        parts.extend(str(d) for d in details)
    skills = list(dict.fromkeys([*item.skills, *(parent.skills if parent else [])]))
    if skills and item.type != "skill":
        parts.append("Skills: " + ", ".join(skills))
    return " ".join(p for p in parts if p)
