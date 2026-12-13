"""Project application and Markdown document library tests."""
from io import BytesIO

from docx import Document as DocxDocument

from tests.conftest import login


def _headers(client, username: str, password: str = "123456") -> dict:
    return {
        "Authorization": f"Bearer {login(client, username, password)}"
    }


def _docx_bytes() -> bytes:
    document = DocxDocument()
    document.add_heading("项目申报书", level=0)
    document.add_heading("项目目标", level=1)
    document.add_paragraph("建立可检索的数学建模项目档案。")
    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "阶段"
    table.cell(0, 1).text = "时间"
    table.cell(1, 0).text = "调研"
    table.cell(1, 1).text = "第一周"
    output = BytesIO()
    document.save(output)
    return output.getvalue()


def test_docx_upload_is_converted_searchable_and_downloadable(client):
    headers = _headers(client, "alice")
    uploaded = client.post(
        "/api/v1/documents/upload",
        files={
            "file": (
                "项目申报书.docx",
                _docx_bytes(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
        data={
            "title": "项目申报书转换测试",
            "category": "meeting_minutes",
            "source_type": "meeting",
            "tags": "会议,数学建模",
        },
        headers=headers,
    )
    assert uploaded.status_code == 201, uploaded.text
    body = uploaded.json()
    assert "# 项目申报书" in body["markdown"]
    assert "| 阶段 | 时间 |" in body["markdown"]
    assert body["tags"] == ["会议", "数学建模"]

    searched = client.get(
        "/api/v1/documents",
        params={"keyword": "可检索", "category": "meeting_minutes"},
        headers=headers,
    )
    assert searched.status_code == 200, searched.text
    assert searched.json()["total"] == 1

    downloaded = client.get(
        f"/api/v1/documents/{body['id']}/download", headers=headers
    )
    assert downloaded.status_code == 200
    assert "建立可检索" in downloaded.text
    assert "text/markdown" in downloaded.headers["content-type"]


def test_project_approval_progress_and_homepage_flow(client):
    owner = _headers(client, "alice")
    other = _headers(client, "carol")
    admin = _headers(client, "admin")

    created = client.post(
        "/api/v1/projects",
        json={
            "title": "数学建模案例库建设",
            "project_type": "academic",
            "summary": "建立协会内部可复用的数学建模案例与讲义资料库。",
            "description": "## 项目背景\n沉淀历次培训和获奖论文经验。",
            "start_date": "2026-12-20",
            "end_date": "2027-03-31",
            "estimated_budget": 3200,
            "members": [{"user_id": 3, "role": "资料整理"}],
        },
        headers=owner,
    )
    assert created.status_code == 201, created.text
    project = created.json()
    project_id = project["id"]
    assert project["status"] == "draft"
    assert {member["user"]["username"] for member in project["members"]} == {
        "alice",
        "carol",
    }

    premature = client.post(
        f"/api/v1/projects/{project_id}/submit", headers=owner
    )
    assert premature.status_code == 400

    uploaded = client.post(
        f"/api/v1/projects/{project_id}/documents",
        files={
            "file": (
                "申报书.md",
                "# 项目申报书\n\n案例库建设计划。".encode(),
                "text/markdown",
            )
        },
        data={"title": "项目申报书", "tags": "申报,案例库"},
        headers=owner,
    )
    assert uploaded.status_code == 201, uploaded.text

    submitted = client.post(
        f"/api/v1/projects/{project_id}/submit", headers=owner
    )
    assert submitted.status_code == 200, submitted.text
    assert submitted.json()["status"] == "pending"
    assert client.get(
        "/api/v1/projects", params={"scope": "home"}, headers=other
    ).json()["total"] == 0

    assert client.post(
        f"/api/v1/projects/{project_id}/review",
        json={"decision": "approve"},
        headers=other,
    ).status_code == 403
    approved = client.post(
        f"/api/v1/projects/{project_id}/review",
        json={"decision": "approve", "review_note": "同意立项。"},
        headers=admin,
    )
    assert approved.status_code == 200, approved.text
    assert approved.json()["status"] == "approved"

    home = client.get(
        "/api/v1/projects", params={"scope": "home"}, headers=other
    )
    assert home.status_code == 200, home.text
    assert home.json()["items"][0]["id"] == project_id

    progress = client.post(
        f"/api/v1/projects/{project_id}/progress",
        json={
            "title": "完成首批案例整理",
            "content": "已整理 10 个历届国赛案例并完成分类。",
            "progress_percent": 35,
        },
        headers=owner,
    )
    assert progress.status_code == 201, progress.text
    refreshed = client.get(
        "/api/v1/projects", params={"scope": "home"}, headers=owner
    ).json()["items"][0]
    assert refreshed["latest_progress"]["progress_percent"] == 35

    documents = client.get(
        "/api/v1/documents",
        params={"project_id": project_id},
        headers=other,
    )
    assert documents.status_code == 200
    assert documents.json()["items"][0]["title"] == "项目申报书"
