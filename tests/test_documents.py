
def register_and_login(client):
    client.post(
        "/register",
        data={
            "username": "documentuser",
            "email": "document@example.com",
            "password": "TestPassword123"
        }
    )

    return client.post(
        "/login",
        data={
            "email": "document@example.com",
            "password": "TestPassword123"
        },
        follow_redirects=True
    )


def test_upload_requires_login(client):
    response = client.get("/upload")

    assert response.status_code == 302
    assert "/login" in response.location


def test_my_documents_requires_login(client):
    response = client.get("/my-documents")

    assert response.status_code == 302
    assert "/login" in response.location


def test_shared_documents_requires_login(client):
    response = client.get("/shared-with-me")

    assert response.status_code == 302
    assert "/login" in response.location


def test_authenticated_user_can_open_upload_page(client):
    register_and_login(client)

    response = client.get("/upload")

    assert response.status_code == 200


def test_authenticated_user_can_open_my_documents(client):
    register_and_login(client)

    response = client.get("/my-documents")

    assert response.status_code == 200
