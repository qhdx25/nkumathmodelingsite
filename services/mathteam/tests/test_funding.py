"""资金审批独立模块的权限、状态机与统计测试。"""
from tests.conftest import login


def _register_and_login(client, username: str) -> tuple[dict, dict]:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "username": username,
            "email": f"{username}@mail.nankai.edu.cn",
            "password": "secret123",
            "real_name": f"{username} 申请人",
            "college": "商学院",
        },
    )
    assert response.status_code == 201, response.text
    token = login(client, username, "secret123")
    return response.json(), {"Authorization": f"Bearer {token}"}


def test_funding_request_and_admin_review_flow(client):
    applicant, applicant_headers = _register_and_login(
        client, "funding_applicant"
    )
    _, other_headers = _register_and_login(client, "funding_other")
    admin_headers = {
        "Authorization": f"Bearer {login(client, 'admin')}"
    }

    assert client.get("/api/v1/funding/requests/mine").status_code == 401

    invalid = client.post(
        "/api/v1/funding/requests",
        json={
            "title": "零金额测试",
            "category": "activity",
            "amount": 0,
            "purpose": "金额必须大于零",
        },
        headers=applicant_headers,
    )
    assert invalid.status_code == 422

    created = client.post(
        "/api/v1/funding/requests",
        json={
            "title": "数学建模校内培训活动经费",
            "category": "activity",
            "amount": 1288.50,
            "purpose": "支付培训场地、资料印刷和指导教师交通费用。",
            "budget_details": "场地 800 元；资料 288.50 元；交通 200 元。",
            "expected_date": "2026-12-20",
        },
        headers=applicant_headers,
    )
    assert created.status_code == 201, created.text
    request = created.json()
    request_id = request["id"]
    assert request["status"] == "pending"
    assert request["amount"] == 1288.5
    assert request["applicant"]["id"] == applicant["id"]
    assert [event["action"] for event in request["timeline"]] == ["submitted"]

    mine = client.get(
        "/api/v1/funding/requests/mine", headers=applicant_headers
    )
    assert mine.status_code == 200
    assert any(item["id"] == request_id for item in mine.json())

    # 其他普通用户不能越权查看或审批。
    assert client.get(
        f"/api/v1/funding/requests/{request_id}", headers=other_headers
    ).status_code == 403
    assert client.post(
        f"/api/v1/funding/requests/{request_id}/review",
        json={"decision": "approve"},
        headers=other_headers,
    ).status_code == 403

    queue = client.get(
        "/api/v1/funding/admin/requests",
        params={"status": "pending", "keyword": "校内培训活动"},
        headers=admin_headers,
    )
    assert queue.status_code == 200, queue.text
    assert queue.json()["total"] == 1
    assert queue.json()["items"][0]["id"] == request_id

    before = client.get(
        "/api/v1/funding/admin/stats", headers=admin_headers
    ).json()
    assert before["pending"] >= 1

    missing_note = client.post(
        f"/api/v1/funding/requests/{request_id}/review",
        json={"decision": "reject"},
        headers=admin_headers,
    )
    assert missing_note.status_code == 400

    approved = client.post(
        f"/api/v1/funding/requests/{request_id}/review",
        json={"decision": "approve", "review_note": "预算合理，同意报销。"},
        headers=admin_headers,
    )
    assert approved.status_code == 200, approved.text
    approved_data = approved.json()
    assert approved_data["status"] == "approved"
    assert approved_data["review_note"] == "预算合理，同意报销。"
    assert [event["action"] for event in approved_data["timeline"]] == [
        "submitted",
        "approved",
    ]

    duplicate_review = client.post(
        f"/api/v1/funding/requests/{request_id}/review",
        json={"decision": "reject", "review_note": "重复审批"},
        headers=admin_headers,
    )
    assert duplicate_review.status_code == 400

    details = client.get(
        f"/api/v1/funding/requests/{request_id}", headers=applicant_headers
    )
    assert details.status_code == 200
    assert details.json()["status"] == "approved"

    notifications = client.get(
        "/api/v1/messages/notifications", headers=applicant_headers
    ).json()
    assert any(item["title"] == "资金申请审批结果" for item in notifications)

    after = client.get(
        "/api/v1/funding/admin/stats", headers=admin_headers
    ).json()
    assert after["approved"] == before["approved"] + 1
    assert after["approved_amount"] >= before["approved_amount"] + 1288.5
