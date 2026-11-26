from pathlib import Path

JD = (Path(__file__).parent.parent / "fixtures" / "sample_jd.txt").read_text("utf-8")
API = "/api/v1"


async def _seed_profile(client, headers):
    async def add(**body):
        res = await client.post(f"{API}/profile/items", json=body, headers=headers)
        assert res.status_code == 201, res.text
        return res.json()

    await add(type="skill", text="Python", skills=["Python"])
    proj = await add(
        type="project", text="Study Buddy RAG assistant", skills=["LangChain"], start_date="2025"
    )
    await add(
        type="project_bullet",
        parent_id=proj["id"],
        text="Built a retrieval-augmented generation pipeline with ChromaDB embeddings",
    )


async def test_analyze_application_end_to_end(client, auth_headers):
    await _seed_profile(client, auth_headers)
    res = await client.post(f"{API}/applications", json={"jd_text": JD}, headers=auth_headers)
    assert res.status_code == 201, res.text
    app_id = res.json()["id"]
    assert res.json()["analysis"] is None

    res = await client.post(f"{API}/applications/{app_id}/analyze", headers=auth_headers)
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["role"] == "AI Engineer Intern"  # filled from the analysis
    report = body["analysis"]
    assert report["jd"]["method"] == "rules"
    labels = {g["requirement"]["name"]: g for g in report["gaps"]["items"]}
    assert labels["python"]["label"] == "matched"
    assert labels["langchain"]["label"] == "matched"
    assert labels["rag"]["label"] == "matched"
    assert labels["rag"]["evidence"][0]["evidence_id"].startswith("proj_")
    assert labels["aws"]["label"] == "missing" and "aws" in labels["aws"]["question"]
    assert 0 < report["gaps"]["fit_percent"] < 100
    assert report["gaps"]["unembedded_items"] == 0

    listed = (await client.get(f"{API}/applications", headers=auth_headers)).json()
    assert listed[0]["fit_percent"] == report["gaps"]["fit_percent"]


async def test_application_crud_and_isolation(client, auth_headers):
    from tests.integration.conftest import register_and_login

    res = await client.post(
        f"{API}/applications", json={"jd_text": JD, "company": "Nimbus"}, headers=auth_headers
    )
    app_id = res.json()["id"]
    res = await client.patch(
        f"{API}/applications/{app_id}", json={"status": "applied"}, headers=auth_headers
    )
    assert res.json()["status"] == "applied"

    other = await register_and_login(client, "eve@example.com")
    assert (await client.get(f"{API}/applications/{app_id}", headers=other)).status_code == 404
    assert (
        await client.post(f"{API}/applications/{app_id}/analyze", headers=other)
    ).status_code == 404

    assert (
        await client.delete(f"{API}/applications/{app_id}", headers=auth_headers)
    ).status_code == 204
    assert (await client.get(f"{API}/applications", headers=auth_headers)).json() == []


async def test_short_jd_rejected(client, auth_headers):
    res = await client.post(
        f"{API}/applications", json={"jd_text": "too short"}, headers=auth_headers
    )
    assert res.status_code == 422
