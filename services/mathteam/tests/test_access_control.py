"""Database-driven identity and permission matrix tests."""
from tests.conftest import login


def test_admin_can_read_and_update_permission_matrix(client):
    token = login(client, "admin")
    headers = {"Authorization": f"Bearer {token}"}

    matrix = client.get("/api/v1/access/matrix", headers=headers)
    assert matrix.status_code == 200, matrix.text
    data = matrix.json()
    assert {row["key"] for row in data["identities"]} == {
        "student",
        "teacher",
        "association_staff",
        "council_member",
        "standing_council_member",
        "presidium_member",
        "secretariat_member",
        "website_operator",
    }
    student = next(
        row for row in data["identities"] if row["key"] == "student"
    )
    assert "teams.view" in student["permission_keys"]

    removed = client.put(
        "/api/v1/access/identities/student/permissions",
        json={
            "permission_keys": [
                key
                for key in student["permission_keys"]
                if key != "documents.create"
            ]
        },
        headers=headers,
    )
    assert removed.status_code == 200, removed.text
    updated = next(
        row
        for row in removed.json()["identities"]
        if row["key"] == "student"
    )
    assert "documents.create" not in updated["permission_keys"]
    restored = client.put(
        "/api/v1/access/identities/student/permissions",
        json={"permission_keys": student["permission_keys"]},
        headers=headers,
    )
    assert restored.status_code == 200


def test_dynamic_permission_is_enforced_for_business_api(client):
    admin = {"Authorization": f"Bearer {login(client, 'admin')}"}
    alice = {"Authorization": f"Bearer {login(client, 'alice')}"}

    matrix = client.get("/api/v1/access/matrix", headers=admin).json()
    student = next(
        row for row in matrix["identities"] if row["key"] == "student"
    )
    without_take = [
        key
        for key in student["permission_keys"]
        if key != "assessments.take"
    ]
    assert client.put(
        "/api/v1/access/identities/student/permissions",
        json={"permission_keys": without_take},
        headers=admin,
    ).status_code == 200
    assert client.get("/api/v1/assessments", headers=alice).status_code == 403

    restored = client.put(
        "/api/v1/access/identities/student/permissions",
        json={"permission_keys": student["permission_keys"]},
        headers=admin,
    )
    assert restored.status_code == 200
    assert client.get("/api/v1/assessments", headers=alice).status_code == 200


def test_operator_can_assign_an_additional_identity(client):
    admin = {"Authorization": f"Bearer {login(client, 'admin')}"}
    users = client.get(
        "/api/v1/access/users",
        params={"keyword": "alice"},
        headers=admin,
    )
    assert users.status_code == 200, users.text
    alice = users.json()["items"][0]
    updated = client.put(
        f"/api/v1/access/users/{alice['id']}/identities",
        json={"identities": ["student", "secretariat_member"]},
        headers=admin,
    )
    assert updated.status_code == 200, updated.text
    assert "secretariat_member" in updated.json()["identities"]
    assert "documents.manage" in updated.json()["effective_permissions"]
    restored = client.put(
        f"/api/v1/access/users/{alice['id']}/identities",
        json={"identities": ["student"]},
        headers=admin,
    )
    assert restored.status_code == 200


def test_workspace_lists_independent_modules(client):
    student = {"Authorization": f"Bearer {login(client, 'carol')}"}
    response = client.get("/api/v1/workspace/modules", headers=student)
    assert response.status_code == 200, response.text
    modules = {item["key"]: item for item in response.json()}
    assert set(modules) == {
        "teams",
        "assessments",
        "funding",
        "projects",
        "documents",
    }
    assert all(item["accessible"] for item in modules.values())
