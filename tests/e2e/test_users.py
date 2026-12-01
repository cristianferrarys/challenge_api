async def authenticate(client, email="test@example.com"):

    user = {
        "name": "Usuario Test",
        "email": email,
        "password": "Password123!",
    }

    response = await client.post("/users", json=user)

    assert response.status_code == 201, response.text

    user_id = response.json()["id"]

    response = await client.post(
        "/auth/token",
        data={
            "username": user["email"],
            "password": user["password"],
        },
    )

    assert response.status_code == 200, response.text

    headers = {
        "Authorization": f"Bearer {response.json()['access_token']}"
    }

    return user_id, headers


async def test_get_current_user(client):

    user_id, headers = await authenticate(client)

    response = await client.get(
        "/users/me",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["id"] == user_id
    assert response.json()["email"] == "test@example.com"


async def test_update_user_ok(client):

    user_id, headers = await authenticate(client)

    payload = {
        "name": "Usuario actualizado",
        "email": "update@example.com",
    }

    response = await client.patch(
        "/users/me",
        headers=headers,
        json=payload,
    )

    assert response.status_code == 200, response.text
    assert response.json()["id"] == user_id
    assert response.json()["name"] == payload["name"]
    assert response.json()["email"] == payload["email"]

    # Verificar persistencia
    response = await client.get(
        "/users/me",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["email"] == payload["email"]


async def test_update_user_without_token(client):

    response = await client.patch(
        "/users/me",
        json={"name": "Usuario actualizado"},
    )

    assert response.status_code == 401


async def test_update_another_user(client):

    user_id_a, headers_a = await authenticate(
        client, "user_a@example.com"
    )

    user_id_b, headers_b = await authenticate(
        client, "user_b@example.com"
    )

    # Usuario A intenta modificar al usuario B
    response = await client.patch(
        "/users/me",
        params={"user_id": user_id_b},
        headers=headers_a,
        json={"name": "Nombre modificado"},
    )

    assert response.status_code == 200

    # Solamente debe modificarse el usuario A
    assert response.json()["id"] == user_id_a

    # Verificar que el usuario B no fue modificado
    response = await client.get(
        "/users/me",
        headers=headers_b,
    )

    assert response.status_code == 200
    assert response.json()["id"] == user_id_b
    assert response.json()["name"] == "Usuario Test"


async def test_update_user_duplicate_email(client):

    _, headers_a = await authenticate(
        client, "user_a@example.com"
    )

    await authenticate(
        client, "user_b@example.com"
    )

    response = await client.patch(
        "/users/me",
        headers=headers_a,
        json={"email": "user_b@example.com"},
    )

    assert response.status_code == 409


async def test_update_user_invalid_email(client):

    _, headers = await authenticate(client)

    response = await client.patch(
        "/users/me",
        headers=headers,
        json={"email": "email-invalido"},
    )

    assert response.status_code == 422


async def test_update_user_null_name(client):

    _, headers = await authenticate(client)

    response = await client.patch(
        "/users/me",
        headers=headers,
        json={"name": None},
    )

    assert response.status_code == 422
