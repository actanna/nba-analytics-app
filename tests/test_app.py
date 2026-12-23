import pytest

from app import create_app


@pytest.fixture
def client():
    return create_app().test_client()


def test_home_page_loads(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"NBA Analytics" in response.data


@pytest.mark.parametrize("path", ["/static/css/style.css", "/static/js/main.js"])
def test_static_files_load(client, path):
    assert client.get(path).status_code == 200
