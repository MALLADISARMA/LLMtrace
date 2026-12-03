from fastapi.testclient import TestClient

from examples.gemini_playground.app import app


client = TestClient(app)


def test_playground_page_loads():
    response = client.get("/")
    assert response.status_code == 200
    assert "Gemini test playground" in response.text


def test_playground_rejects_empty_prompt():
    response = client.post("/run", json={"prompt": ""})
    assert response.status_code == 422
