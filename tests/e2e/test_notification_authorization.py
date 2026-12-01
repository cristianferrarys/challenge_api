async def authenticate(client, email):

    password = "Password123!"
    response = await client.post(
        "/users",
        json={
            "name": "Usuario Test",
            "email": email,
            "password": password,
        },
    )

    assert response.status_code == 201, response.text

    response = await client.post(
        "/auth/token",
        data={
            "username": email,
            "password": password,
        },
    )

    assert response.status_code == 200, response.text

    return {
        "Authorization": f"Bearer {response.json()['access_token']}"
    }


async def create_notification(client, headers):

    response = await client.post(
        "/notifications",
        headers=headers,
        json={
            "titulo": "Notificacion privada",
            "contenido": "Contenido privado",
            "canal": "email",
            "destinatario": "test@example.com",
        },
    )

    assert response.status_code == 201, response.text

    return response.json()


async def test_list_only_owned_notifications(client):

    headers_a = await authenticate(
        client, "user_a@example.com"
    )

    headers_b = await authenticate(
        client, "user_b@example.com"
    )

    notification_a = await create_notification(
        client, headers_a
    )

    notification_b = await create_notification(
        client, headers_b
    )

    response = await client.get(
        "/notifications",
        headers=headers_a,
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["id"] == notification_a["id"]
    assert data[0]["id"] != notification_b["id"]

    response = await client.get(
        "/notifications",
        headers=headers_b,
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["id"] == notification_b["id"]



import pytest


@pytest.mark.parametrize(
    "method",
    ["GET", "PUT", "DELETE"],
)
async def test_access_another_user_notification(
    client,
    method,
):

    headers_a = await authenticate(
        client, "user_a@example.com"
    )

    headers_b = await authenticate(
        client, "user_b@example.com"
    )

    notification = await create_notification(
        client, headers_a
    )

    notification_id = notification["id"]

    kwargs = {}

    if method == "PUT":
        kwargs["json"] = {
            "titulo": "Notificacion modificada",
            "contenido": "Contenido modificado",
            "canal": "email",
            "destinatario": "update@example.com",
        }

    # Usuario B intenta acceder a una notificación de A
    response = await client.request(
        method,
        f"/notifications/{notification_id}",
        headers=headers_b,
        **kwargs,
    )

    assert response.status_code == 404

    # Verificar que la notificación original sigue intacta
    response = await client.get(
        f"/notifications/{notification_id}",
        headers=headers_a,
    )

    assert response.status_code == 200
    assert response.json() == notification
