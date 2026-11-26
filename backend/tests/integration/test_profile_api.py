from pathlib import Path

from tests.integration.conftest import register_and_login

SAMPLE = (Path(__file__).parent.parent / "fixtures" / "sample_resume.txt").read_text("utf-8")
API = "/api/v1/profile"


async def _add(client, headers, **body):
    res = await client.post(f"{API}/items", json=body, headers=headers)
    assert res.status_code == 201, res.text
    return res.json()


async def test_new_user_has_empty_profile_with_email(client, auth_headers):
    res = await client.get(API, headers=auth_headers)
    assert res.status_code == 200
    body = res.json()
    assert body["items"] == []
    assert body["personal"]["email"] == "ada@example.com"


async def test_item_crud_and_evidence_ids(client, auth_headers):
    proj = await _add(
        client,
        auth_headers,
        type="project",
        text="Study Buddy",
        skills=["Python", "python "],
        start_date="2024-01",
    )
    assert proj["id"].startswith("proj_")
    assert proj["skills"] == ["Python"]  # de-duplicated case-insensitively
    assert proj["source"] == "manual"

    bullet = await _add(
        client,
        auth_headers,
        type="project_bullet",
        parent_id=proj["id"],
        text="Built a RAG assistant with ChromaDB",
    )
    assert bullet["id"].startswith(proj["id"] + ".b")

    res = await client.patch(
        f"{API}/items/{bullet['id']}", json={"text": "Built a RAG assistant"}, headers=auth_headers
    )
    assert res.status_code == 200
    assert res.json()["text"] == "Built a RAG assistant"

    # Deleting the project cascades to its bullets.
    res = await client.delete(f"{API}/items/{proj['id']}", headers=auth_headers)
    assert res.status_code == 204
    assert (await client.get(API, headers=auth_headers)).json()["items"] == []


async def test_bullet_rules(client, auth_headers):
    skill = await _add(client, auth_headers, type="skill", text="Python")
    res = await client.post(
        f"{API}/items", json={"type": "project_bullet", "text": "x"}, headers=auth_headers
    )
    assert res.status_code == 422
    res = await client.post(
        f"{API}/items",
        json={"type": "project_bullet", "text": "x", "parent_id": skill["id"]},
        headers=auth_headers,
    )
    assert res.status_code == 422
    res = await client.post(
        f"{API}/items",
        json={"type": "skill", "text": "x", "parent_id": skill["id"]},
        headers=auth_headers,
    )
    assert res.status_code == 422


async def test_dates_validated(client, auth_headers):
    res = await client.post(
        f"{API}/items",
        json={
            "type": "experience",
            "text": "Intern",
            "start_date": "2025-06",
            "end_date": "2025-01",
        },
        headers=auth_headers,
    )
    assert res.status_code == 422
    ok = await _add(
        client,
        auth_headers,
        type="experience",
        text="Intern",
        start_date="2025-06",
        end_date="2025",
    )
    assert ok["end_date"] == "2025"
    res = await client.patch(
        f"{API}/items/{ok['id']}", json={"position": None}, headers=auth_headers
    )
    assert res.status_code == 422


async def test_users_cannot_touch_each_others_items(client, auth_headers):
    mine = await _add(client, auth_headers, type="skill", text="Python")
    other = await register_and_login(client, "mallory@example.com")

    assert (await client.get(API, headers=other)).json()["items"] == []
    res = await client.patch(f"{API}/items/{mine['id']}", json={"text": "hax"}, headers=other)
    assert res.status_code == 404
    res = await client.delete(f"{API}/items/{mine['id']}", headers=other)
    assert res.status_code == 404
    res = await client.post(
        f"{API}/items",
        json={"type": "project_bullet", "text": "x", "parent_id": mine["id"]},
        headers=other,
    )
    assert res.status_code == 422


async def test_completion(client, auth_headers):
    res = await client.get(f"{API}/completion", headers=auth_headers)
    assert res.json()["percent"] == 0
    await client.put(
        f"{API}/personal", json={"name": "Ada", "email": "ada@example.com"}, headers=auth_headers
    )
    await _add(client, auth_headers, type="project", text="Engine")
    body = (await client.get(f"{API}/completion", headers=auth_headers)).json()
    assert body["percent"] == 35
    assert body["sections"]["project"] is True
    assert "experience" in body["missing"]


async def test_import_then_confirm(client, auth_headers):
    from io import BytesIO

    from docx import Document

    doc = Document()
    for line in SAMPLE.splitlines():
        doc.add_paragraph(line)
    buf = BytesIO()
    doc.save(buf)

    res = await client.post(
        f"{API}/import",
        files={"file": ("resume.docx", buf.getvalue(), "application/octet-stream")},
        headers=auth_headers,
    )
    assert res.status_code == 200, res.text
    draft = res.json()
    # Nothing saved yet.
    assert (await client.get(API, headers=auth_headers)).json()["items"] == []

    res = await client.post(f"{API}/import/confirm", json=draft, headers=auth_headers)
    assert res.status_code == 200, res.text
    profile = res.json()
    assert profile["personal"]["name"] == "Priya Sharma"
    assert profile["personal"]["email"] == "ada@example.com"  # existing value kept
    items = profile["items"]
    assert all(i["source"] == "import" for i in items)
    assert len(items) == len(draft["items"])
    bullets = [i for i in items if i["type"] == "experience_bullet"]
    parents = {i["id"] for i in items if i["type"] == "experience"}
    assert bullets and all(b["parent_id"] in parents for b in bullets)


async def test_import_rejects_unsupported_file(client, auth_headers):
    res = await client.post(
        f"{API}/import",
        files={"file": ("notes.txt", b"hello", "text/plain")},
        headers=auth_headers,
    )
    assert res.status_code == 415
    assert res.json()["error"]["code"] == "UNSUPPORTED_FILE"
