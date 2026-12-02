"""线上测试、版本提交与教师阅卷的端到端回归测试。"""
from datetime import datetime, timedelta, timezone

from tests.conftest import login


def _headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _iso(offset_minutes: int) -> str:
    return (
        datetime.now(timezone.utc) + timedelta(minutes=offset_minutes)
    ).isoformat()


def _create_assessment(
    client,
    headers: dict,
    *,
    title: str = "数学建模线上测试",
    start_offset: int = -5,
    end_offset: int = 30,
) -> dict:
    response = client.post(
        "/api/v1/assessments",
        json={
            "title": title,
            "description": "测试说明",
            "instructions": "请在规定时间内提交完整作答",
            "start_at": _iso(start_offset),
            "end_at": _iso(end_offset),
            "max_score": 100,
        },
        headers=headers,
    )
    assert response.status_code == 201, response.text
    return response.json()


def _add_materials(client, headers: dict, assessment_id: int) -> None:
    paper = client.post(
        f"/api/v1/assessments/{assessment_id}/files",
        params={"kind": "paper"},
        files={
            "file": (
                "试题.pdf",
                b"%PDF-1.4\nassessment-paper\n%%EOF",
                "application/pdf",
            )
        },
        headers=headers,
    )
    assert paper.status_code == 201, paper.text
    bundle = client.post(
        f"/api/v1/assessments/{assessment_id}/files",
        params={"kind": "bundle"},
        files={
            "file": (
                "数据附件.zip",
                b"PK\x03\x04demo-data",
                "application/zip",
            )
        },
        headers=headers,
    )
    assert bundle.status_code == 201, bundle.text


def _publish(client, headers: dict, assessment_id: int) -> dict:
    response = client.post(
        f"/api/v1/assessments/{assessment_id}/publish",
        headers=headers,
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_admin_creates_teacher_with_default_admin_permission(client):
    admin_headers = _headers(login(client, "admin"))
    response = client.post(
        "/api/v1/admin/users/teachers",
        json={
            "username": "teacher_new",
            "email": "teacher_new@example.com",
            "password": "teacher123",
            "real_name": "新指导教师",
            "school": "南开大学",
            "college": "数学科学学院",
        },
        headers=admin_headers,
    )
    assert response.status_code == 201, response.text
    assert response.json()["role"] == "teacher"
    assert response.json()["is_admin"] is True

    token = login(client, "teacher_new", "teacher123")
    me = client.get("/api/v1/auth/me", headers=_headers(token))
    assert me.status_code == 200
    assert me.json()["role"] == "teacher"
    assert me.json()["is_admin"] is True


def test_teacher_role_remains_independent_after_admin_permission_is_removed(client):
    admin_headers = _headers(login(client, "admin"))
    created = client.post(
        "/api/v1/admin/users/teachers",
        json={
            "username": "teacher_independent",
            "email": "teacher_independent@example.com",
            "password": "teacher123",
            "real_name": "独立阅卷教师",
            "school": "南开大学",
        },
        headers=admin_headers,
    )
    assert created.status_code == 201, created.text
    teacher_id = created.json()["id"]
    removed_admin = client.patch(
        f"/api/v1/admin/users/{teacher_id}/admin",
        params={"enable": False},
        headers=admin_headers,
    )
    assert removed_admin.status_code == 200
    assert removed_admin.json()["is_admin"] is False

    teacher_headers = _headers(login(client, "teacher_independent", "teacher123"))
    own = _create_assessment(
        client,
        teacher_headers,
        title="非管理员教师自己的测试",
    )
    assert own["created_by"] == teacher_id
    assert client.get(
        "/api/v1/assessments/manage", headers=teacher_headers
    ).status_code == 200


def test_assessment_submission_versions_grading_and_results(client):
    teacher_headers = _headers(login(client, "teacher"))
    alice_headers = _headers(login(client, "alice"))

    assessment = _create_assessment(
        client, teacher_headers, title="版本与阅卷端到端测试"
    )
    assessment_id = assessment["id"]
    assert assessment["phase"] == "draft"
    assert client.get(
        "/api/v1/assessments", headers=alice_headers
    ).json() == []

    _add_materials(client, teacher_headers, assessment_id)
    published = _publish(client, teacher_headers, assessment_id)
    assert published["phase"] == "open"
    assert published["can_enter"] is True
    assert {item["kind"] for item in published["files"]} == {
        "paper",
        "bundle",
    }

    listing = client.get("/api/v1/assessments", headers=alice_headers)
    assert listing.status_code == 200
    item = next(
        row for row in listing.json() if row["id"] == assessment_id
    )
    assert item["can_enter"] is True
    assert len(item["files"]) == 2

    paper = next(
        file for file in item["files"] if file["kind"] == "paper"
    )
    downloaded = client.get(paper["download_url"], headers=alice_headers)
    assert downloaded.status_code == 200
    assert downloaded.content.startswith(b"%PDF")

    first = client.post(
        f"/api/v1/assessments/{assessment_id}/submissions",
        files=[
            (
                "files",
                ("第一次作答.pdf", b"first-version", "application/pdf"),
            )
        ],
        headers=alice_headers,
    )
    assert first.status_code == 201, first.text
    assert first.json()["latest_version"] == 1

    second = client.post(
        f"/api/v1/assessments/{assessment_id}/submissions",
        files=[
            (
                "files",
                ("最终作答.docx", b"second-version", "application/octet-stream"),
            ),
            (
                "files",
                ("运行说明.txt", b"run instructions", "text/plain"),
            ),
        ],
        headers=alice_headers,
    )
    assert second.status_code == 201, second.text
    payload = second.json()
    assert payload["latest_version"] == 2
    assert len(payload["files"]) == 2
    submission_id = payload["id"]

    teacher_rows = client.get(
        f"/api/v1/assessments/{assessment_id}/submissions",
        headers=teacher_headers,
    )
    assert teacher_rows.status_code == 200
    row = next(
        item
        for item in teacher_rows.json()
        if item["submission_id"] == submission_id
    )
    assert row["version_count"] == 2
    assert row["latest_version"] == 2
    assert row["file_count"] == 2

    detail = client.get(
        f"/api/v1/assessments/submissions/{submission_id}",
        headers=teacher_headers,
    )
    assert detail.status_code == 200, detail.text
    assert len(detail.json()["versions"]) == 2

    graded = client.post(
        f"/api/v1/assessments/submissions/{submission_id}/grade",
        json={"score": 88.5, "comment": "模型完整，继续保持"},
        headers=teacher_headers,
    )
    assert graded.status_code == 200, graded.text
    assert graded.json()["score"] == 88.5

    results = client.get("/api/v1/assessments/results", headers=alice_headers)
    assert results.status_code == 200
    result = next(
        item
        for item in results.json()
        if item["assessment_id"] == assessment_id
    )
    assert result["score"] == 88.5
    assert result["submission_version"] == 2
    assert result["rank"] == 1

    third = client.post(
        f"/api/v1/assessments/{assessment_id}/submissions",
        files=[
            (
                "files",
                ("最终修订.pdf", b"third-version", "application/pdf"),
            )
        ],
        headers=alice_headers,
    )
    assert third.status_code == 201
    assert third.json()["is_graded"] is False
    results_after_resubmit = client.get(
        "/api/v1/assessments/results", headers=alice_headers
    ).json()
    assert all(
        item["assessment_id"] != assessment_id
        for item in results_after_resubmit
    )

    regraded = client.post(
        f"/api/v1/assessments/submissions/{submission_id}/grade",
        json={"score": 92, "comment": "最终版本已复核"},
        headers=teacher_headers,
    )
    assert regraded.status_code == 200
    latest_result = client.get(
        "/api/v1/assessments/results", headers=alice_headers
    ).json()
    latest = next(
        item
        for item in latest_result
        if item["assessment_id"] == assessment_id
    )
    assert latest["score"] == 92
    assert latest["submission_version"] == 3


def test_assessment_role_and_time_boundaries(client):
    teacher_headers = _headers(login(client, "teacher"))
    alice_headers = _headers(login(client, "alice"))

    assert client.get(
        "/api/v1/assessments/manage", headers=alice_headers
    ).status_code == 403
    assert client.get(
        "/api/v1/assessments/results", headers=teacher_headers
    ).status_code == 403

    assessment = _create_assessment(
        client,
        teacher_headers,
        title="已结束测试",
        start_offset=-120,
        end_offset=-60,
    )
    _add_materials(client, teacher_headers, assessment["id"])
    _publish(client, teacher_headers, assessment["id"])

    listing = client.get("/api/v1/assessments", headers=alice_headers)
    item = next(
        row for row in listing.json() if row["id"] == assessment["id"]
    )
    assert item["can_enter"] is False
    assert item["phase"] == "ended"

    rejected = client.post(
        f"/api/v1/assessments/{assessment['id']}/submissions",
        files={
            "files": ("late.pdf", b"too late", "application/pdf"),
        },
        headers=alice_headers,
    )
    assert rejected.status_code == 400

    paper = next(
        file for file in item["files"] if file["kind"] == "paper"
    )
    assert client.get(
        paper["download_url"], headers=alice_headers
    ).status_code == 403
