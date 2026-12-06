
def test_register_success(client):
    response = client.post(
        "/register",
        data={
            "username": "testuser",
            "email": "test@example.com",
            "password": "TestPassword123"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Registration successful" in response.data


def test_register_duplicate_email(client):
    user_data = {
        "username": "testuser",
        "email": "test@example.com",
        "password": "TestPassword123"
    }

    client.post("/register", data=user_data)

    duplicate_data = {
        "username": "anotheruser",
        "email": "test@example.com",
        "password": "AnotherPassword123"
    }

    response = client.post(
        "/register",
        data=duplicate_data,
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"already exists" in response.data


def test_login_success(client):
    client.post(
        "/register",
        data={
            "username": "testuser",
            "email": "test@example.com",
            "password": "TestPassword123"
        }
    )

    response = client.post(
        "/login",
        data={
            "email": "test@example.com",
            "password": "TestPassword123"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Login successful" in response.data


def test_login_invalid_password(client):
    client.post(
        "/register",
        data={
            "username": "testuser",
            "email": "test@example.com",
            "password": "TestPassword123"
        }
    )

    response = client.post(
        "/login",
        data={
            "email": "test@example.com",
            "password": "WrongPassword123"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Invalid email or password" in response.data
