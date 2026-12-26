"""Tests for the CRUD endpoints."""
from fastapi import status


def test_index_returns_links(client):
    response = client.get("/")
    assert response.status_code == status.HTTP_200_OK
    body = response.json()
    assert body["docs"] == "/docs"
    assert "/records" in body["endpoints"]


def test_create_record(client):
    response = client.post("/records", json={"title": "Buy milk", "content": "2 litres"})
    assert response.status_code == status.HTTP_201_CREATED

    body = response.json()
    assert body["id"] == 1
    assert body["title"] == "Buy milk"
    assert body["content"] == "2 litres"
    assert body["created_at"]
    assert body["updated_at"]


def test_create_record_without_content_defaults_to_empty_string(client):
    response = client.post("/records", json={"title": "Call bank"})
    assert response.status_code == status.HTTP_201_CREATED
    assert response.json()["content"] == ""


def test_create_record_rejects_empty_title(client):
    response = client.post("/records", json={"title": ""})
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


def test_list_records_is_ordered_and_paginated(client):
    for index in range(5):
        client.post("/records", json={"title": f"task {index}"})

    first_page = client.get("/records", params={"limit": 2}).json()
    assert [item["title"] for item in first_page] == ["task 0", "task 1"]

    second_page = client.get("/records", params={"skip": 2, "limit": 2}).json()
    assert [item["title"] for item in second_page] == ["task 2", "task 3"]


def test_get_single_record(client):
    created = client.post("/records", json={"title": "Note", "content": "body"}).json()
    response = client.get(f"/records/{created['id']}")
    assert response.status_code == status.HTTP_200_OK
    assert response.json() == created


def test_get_missing_record_returns_404(client):
    response = client.get("/records/999")
    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert "not found" in response.json()["detail"]


def test_update_record(client):
    created = client.post("/records", json={"title": "Old", "content": "old body"}).json()
    response = client.put(f"/records/{created['id']}", json={"title": "New", "content": "new body"})
    assert response.status_code == status.HTTP_200_OK

    body = response.json()
    assert body["title"] == "New"
    assert body["content"] == "new body"
    assert body["id"] == created["id"]


def test_partial_update_keeps_other_fields(client):
    created = client.post("/records", json={"title": "Keep me", "content": "original"}).json()
    body = client.put(f"/records/{created['id']}", json={"content": "changed"}).json()
    assert body["title"] == "Keep me"
    assert body["content"] == "changed"


def test_update_missing_record_returns_404(client):
    response = client.put("/records/999", json={"title": "x"})
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_delete_record(client):
    created = client.post("/records", json={"title": "delete me"}).json()

    response = client.delete(f"/records/{created['id']}")
    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert response.content == b""

    assert client.get(f"/records/{created['id']}").status_code == status.HTTP_404_NOT_FOUND
    assert client.get("/records").json() == []


def test_delete_missing_record_returns_404(client):
    response = client.delete("/records/999")
    assert response.status_code == status.HTTP_404_NOT_FOUND
