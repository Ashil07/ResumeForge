import json
from pathlib import Path

from tests.integration.test_applications_api import _seed_profile

JD = (Path(__file__).parent.parent / "fixtures" / "sample_jd.txt").read_text("utf-8")
API = "/api/v1"


def parse_sse(body: str) -> list[tuple[str, dict]]:
    events = []
    for block in body.strip().split("\n\n"):
        lines = dict(line.split(": ", 1) for line in block.splitlines() if ": " in line)
        events.append((lines["event"], json.loads(lines["data"])))
    return events


async def _post_sse(client, url, headers, body):
    res = await client.post(url, json=body, headers=headers)
    assert res.status_code == 200, res.text
    assert res.headers["content-type"].startswith("text/event-stream")
    return parse_sse(res.text)


async def test_generate_answer_gaps_review_and_approve(client, auth_headers):
    await _seed_profile(client, auth_headers)
    app_id = (
        await client.post(f"{API}/applications", json={"jd_text": JD}, headers=auth_headers)
    ).json()["id"]

    events = await _post_sse(client, f"{API}/applications/{app_id}/generate", auth_headers, {})
    names = [e for e, _ in events]
    assert names[-1] == "state" and "needs_input" in names
    nodes = [d["node"] for e, d in events if e == "node"]
    assert nodes[:4] == [
        "jd_analyzer",
        "requirement_extractor",
        "evidence_retriever",
        "gap_analyzer",
    ]
    run = events[-1][1]
    assert run["status"] == "needs_gap_answers"
    questions = run["pending"]["questions"]
    docker = next(q for q in questions if q["name"] == "docker")

    # Say yes to Docker (attached to the project), no to the rest.
    profile = (await client.get(f"{API}/profile", headers=auth_headers)).json()
    proj = next(i for i in profile["items"] if i["type"] == "project")
    answers = [
        {
            "requirement_id": q["requirement_id"],
            "name": q["name"],
            "has_experience": q is docker,
            "details": "Containerised the Study Buddy API with Docker" if q is docker else None,
            "parent_id": proj["id"] if q is docker else None,
        }
        for q in questions
    ]
    events = await _post_sse(
        client, f"{API}/runs/{run['id']}/resume", auth_headers, {"gap_answers": answers}
    )
    run = events[-1][1]
    assert run["status"] == "in_review", events
    assert run["draft"]["sections"] and run["ats"]["total"] >= 0
    assert all(c["verdict"] != "unsupported" for c in run["validation"]["checks"])

    # The confirmed answer became a real profile item, tagged as a gap answer.
    profile = (await client.get(f"{API}/profile", headers=auth_headers)).json()
    added = [i for i in profile["items"] if i["source"] == "gap_answer"]
    assert len(added) == 1 and added[0]["parent_id"] == proj["id"]
    # ...and the retriever now finds Docker evidence.
    labels = {g["requirement"]["name"]: g["label"] for g in run["gaps"]["items"]}
    assert labels["docker"] == "matched"

    events = await _post_sse(
        client, f"{API}/runs/{run['id']}/resume", auth_headers, {"review": {"action": "approve"}}
    )
    assert events[-1][1]["status"] == "approved"

    res = await client.get(f"{API}/runs/{run['id']}", headers=auth_headers)
    assert res.json()["status"] == "approved"
    runs = (await client.get(f"{API}/applications/{app_id}/runs", headers=auth_headers)).json()
    assert len(runs) == 1 and runs[0]["status"] == "approved"


async def test_resume_validation(client, auth_headers):
    app_id = (
        await client.post(f"{API}/applications", json={"jd_text": JD}, headers=auth_headers)
    ).json()["id"]
    events = await _post_sse(client, f"{API}/applications/{app_id}/generate", auth_headers, {})
    run_id = events[-1][1]["id"]
    # Waiting for gap answers, so a review decision is rejected.
    res = await client.post(
        f"{API}/runs/{run_id}/resume", json={"review": {"action": "approve"}}, headers=auth_headers
    )
    assert res.status_code == 422


async def test_runs_are_private(client, auth_headers):
    from tests.integration.conftest import register_and_login

    app_id = (
        await client.post(f"{API}/applications", json={"jd_text": JD}, headers=auth_headers)
    ).json()["id"]
    events = await _post_sse(client, f"{API}/applications/{app_id}/generate", auth_headers, {})
    run_id = events[-1][1]["id"]
    other = await register_and_login(client, "trudy@example.com")
    assert (await client.get(f"{API}/runs/{run_id}", headers=other)).status_code == 404
    res = await client.post(f"{API}/applications/{app_id}/generate", json={}, headers=other)
    assert res.status_code == 404


async def test_approved_run_becomes_version_edit_export_download(client, auth_headers):
    await _seed_profile(client, auth_headers)
    app_id = (
        await client.post(f"{API}/applications", json={"jd_text": JD}, headers=auth_headers)
    ).json()["id"]
    run = (await _post_sse(client, f"{API}/applications/{app_id}/generate", auth_headers, {}))[-1][
        1
    ]
    answers = [
        {"requirement_id": q["requirement_id"], "name": q["name"], "has_experience": False}
        for q in run["pending"]["questions"]
    ]
    await _post_sse(
        client, f"{API}/runs/{run['id']}/resume", auth_headers, {"gap_answers": answers}
    )
    await _post_sse(
        client, f"{API}/runs/{run['id']}/resume", auth_headers, {"review": {"action": "approve"}}
    )

    (v1,) = (await client.get(f"{API}/applications/{app_id}/versions", headers=auth_headers)).json()
    assert v1["revision"] == 1 and v1["origin"] == "approved_run"

    # Edit -> revision 2; v1 untouched.
    full = (await client.get(f"{API}/versions/{v1['id']}", headers=auth_headers)).json()
    bullet = next(b for s in full["draft"]["sections"] for e in s["entries"] for b in e["bullets"])
    res = await client.post(
        f"{API}/versions/{v1['id']}/edit",
        headers=auth_headers,
        json={"edits": [{"bullet_id": bullet["id"], "text": "Reworded"}]},
    )
    assert res.status_code == 201, res.text
    v2 = res.json()
    assert v2["revision"] == 2 and v2["parent_version_id"] == v1["id"]
    diff = (
        await client.get(f"{API}/versions/{v2['id']}/diff?against={v1['id']}", headers=auth_headers)
    ).json()
    assert diff["bullets"] == [
        {
            "bullet_id": bullet["id"],
            "change": "changed",
            "before": bullet["text"],
            "after": "Reworded",
        }
    ]

    # Export -> parseability measured, files downloadable.
    assert (
        await client.get(f"{API}/versions/{v2['id']}/files/pdf", headers=auth_headers)
    ).status_code == 404
    exported = (await client.post(f"{API}/versions/{v2['id']}/export", headers=auth_headers)).json()
    parse = next(c for c in exported["ats"]["checks"] if c["name"] == "parseability")
    assert parse["score"] == 1.0 and exported["exported_at"]
    pdf = await client.get(f"{API}/versions/{v2['id']}/files/pdf", headers=auth_headers)
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
    assert "attachment" in pdf.headers["content-disposition"]
    docx = await client.get(f"{API}/versions/{v2['id']}/files/docx", headers=auth_headers)
    assert docx.content[:2] == b"PK"


async def test_delete_account_removes_everything(client, auth_headers):
    await _seed_profile(client, auth_headers)
    res = await client.post(
        f"{API}/auth/me/delete", json={"password": "wrong"}, headers=auth_headers
    )
    assert res.status_code == 401
    res = await client.post(
        f"{API}/auth/me/delete", json={"password": "s3cure-passw0rd"}, headers=auth_headers
    )
    assert res.status_code == 204
    assert (await client.get(f"{API}/auth/me", headers=auth_headers)).status_code == 401
