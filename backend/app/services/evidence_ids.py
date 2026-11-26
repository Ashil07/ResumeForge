"""Evidence ID generation (ADR 0004).

IDs are short, stable, readable strings so they can be cited by resume
bullets and shown in the UI:

    project            -> proj_7f3a91c2
    its bullet         -> proj_7f3a91c2.b04d1
"""

import secrets

PREFIX = {
    "education": "edu",
    "skill": "skill",
    "project": "proj",
    "experience": "exp",
    "certification": "cert",
    "achievement": "ach",
    "hackathon": "hack",
    "link": "link",
}


def new_evidence_id(item_type: str, parent_id: str | None = None) -> str:
    if item_type.endswith("_bullet"):
        if not parent_id:
            raise ValueError("bullet items need a parent_id")
        return f"{parent_id}.b{secrets.token_hex(2)}"
    return f"{PREFIX[item_type]}_{secrets.token_hex(4)}"
