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
