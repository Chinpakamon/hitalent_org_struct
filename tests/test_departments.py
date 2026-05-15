from fastapi.testclient import TestClient


def test_create_department_employee_and_get_tree(client: TestClient) -> None:
    root = client.post("/departments/", json={"name": " Engineering "})
    assert root.status_code == 201
    root_id = root.json()["id"]
    assert root.json()["name"] == "Engineering"

    child = client.post("/departments/", json={"name": "Backend", "parent_id": root_id})
    assert child.status_code == 201
    child_id = child.json()["id"]

    employee = client.post(
        f"/departments/{child_id}/employees/",
        json={"full_name": " Ivan Ivanov ", "position": "Engineer"},
    )
    assert employee.status_code == 201
    assert employee.json()["full_name"] == "Ivan Ivanov"

    response = client.get(f"/departments/{root_id}?depth=2&include_employees=true")
    assert response.status_code == 200
    payload = response.json()
    assert payload["children"][0]["id"] == child_id
    assert payload["children"][0]["employees"][0]["full_name"] == "Ivan Ivanov"


def test_duplicate_department_name_inside_same_parent_is_conflict(client: TestClient) -> None:
    assert client.post("/departments/", json={"name": "Backend"}).status_code == 201
    duplicate = client.post("/departments/", json={"name": " Backend "})
    assert duplicate.status_code == 409


def test_cannot_move_department_inside_own_subtree(client: TestClient) -> None:
    root_id = client.post("/departments/", json={"name": "Root"}).json()["id"]
    child_id = client.post("/departments/", json={"name": "Child", "parent_id": root_id}).json()["id"]

    response = client.patch(f"/departments/{root_id}", json={"parent_id": child_id})

    assert response.status_code == 409


def test_cascade_delete_removes_child_employee(client: TestClient) -> None:
    root_id = client.post("/departments/", json={"name": "Root"}).json()["id"]
    child_id = client.post("/departments/", json={"name": "Child", "parent_id": root_id}).json()["id"]
    client.post(
        f"/departments/{child_id}/employees/",
        json={"full_name": "Grace Hopper", "position": "Engineer"},
    )

    delete_response = client.delete(f"/departments/{root_id}?mode=cascade")

    assert delete_response.status_code == 204
    assert client.get(f"/departments/{child_id}").status_code == 404
