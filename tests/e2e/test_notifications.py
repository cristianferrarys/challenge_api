from uuid import uuid4
import copy

from app.models.notification import Notification
from app.repositories.noti_repository_impl import (
    NotiRepositoryImpl,
)

from app.strategies.email_strategy import EmailStrategy

async def authenticate(client):

    user = {
        "name": "useruser",
        "email": "test@example.com",
        "password": "hola123",
    }
    # Registrar usuario
    response = await client.post("/users", json=user)

    assert response.status_code == 201, response.text

    # Autenticar usuario
    response = await client.post(
        "/auth/token",
        data={
            "username": user["email"],
            "password": user["password"],
        },
    )

    assert response.status_code == 200, response.text

    token = response.json()["access_token"]

    return {
        "Authorization": f"Bearer {token}"
    }


async def test_create_notification(client):

    headers = await authenticate(client)

    response = await client.post(
        "/notifications",
        headers=headers,
        json={
            "titulo": "Notificación de prueba",
            "contenido": "Mensaje de prueba",
            "canal": "email",
            "destinatario": "test@example.com",
        },
    )

    assert response.status_code == 201, response.text
    assert response.json()["canal"] == "email"


async def test_get_notifications(client):

    headers = await authenticate(client)
    response = await client.get(
        "/notifications",
        headers=headers,
    )

    assert response.status_code == 200
    assert isinstance(response.json(), list)


async def test_notifications_without_token(client):

    response = await client.get("/notifications")

    assert response.status_code == 401


"""test con mock db template """
async def test_get_notification_mock(client, mocker):
    """"login """
    headers = await authenticate(client)
    """"login """
    notification_id = uuid4()

    notification = Notification(
        id=notification_id,
        titulo="Notificación simulada",
        contenido="Contenido simulado",
        canal="email",
        destinatario="test@example.com",
    )

    spy = mocker.patch.object(
        NotiRepositoryImpl,
        "find_by_id_and_user_id",
        return_value=notification,
    )

    response = await client.get(
        f"/notifications/{notification_id}",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["id"] == str(notification_id)
    assert response.json()["titulo"] == "Notificación simulada"

    spy.assert_awaited_once()


async def test_notification_not_found(client, mocker):

    headers = await authenticate(client)
    notification_id = uuid4()

    # Mock de la respuesta del repositorio
    spy = mocker.patch.object(
        NotiRepositoryImpl,
        "find_by_id_and_user_id",
        return_value=None,
    )

    # Ejecutar endpoint
    response = await client.get(
        f"/notifications/{notification_id}",
        headers=headers,
    )
    # Validar respuesta HTTP
    assert response.status_code == 404
    # Validar llamada al repositorio
    spy.assert_awaited_once()

"""test con mock db template """

async def test_notification_update_ok(client, mocker):

    headers = await authenticate(client)
    notification_id = uuid4()

    notification = Notification(
        id=notification_id,
        titulo="Notificación simulada",
        contenido="Contenido simulado",
        canal="email",
        destinatario="test@example.com",
    )
    # Mock de la respuesta del repositorio

    spy_find = mocker.patch.object(
        NotiRepositoryImpl,
        "find_by_id_and_user_id",
        return_value=notification,
    )

    spy_save = mocker.patch.object(
        NotiRepositoryImpl,
        "save",
        return_value=notification,
    )

    notification_update = {
        "titulo": "Update Notificación simulada",
        "contenido": "Update Contenido simulado",
        "canal": "email",
        "destinatario": "update@example.com",
    }

    # Ejecutar endpoint
    response = await client.put(
        f"/notifications/{notification_id}",
        headers=headers,
        json=notification_update,
    )
    # Validar respuesta HTTP
    assert response.status_code == 200
    data = response.json()
    # Validar llamada al repositorio
    assert data["titulo"] == notification_update["titulo"]
    assert data["contenido"] == notification_update["contenido"]
    assert data["destinatario"] == notification_update["destinatario"]
    spy_find.assert_awaited_once()
    spy_save.assert_awaited_once_with(notification)



async def test_update_notification_without_resend(client, mocker):

    headers = await authenticate(client)

    payload = {
        "titulo": "Notificacion original",
        "contenido": "Contenido original",
        "canal": "email",
        "destinatario": "test@example.com",
    }

    response = await client.post(
        "/notifications",
        headers=headers,
        json=payload,
    )

    assert response.status_code == 201

    notification_id = response.json()["id"]

    spy_validate = mocker.spy(EmailStrategy, "validate")
    spy_send = mocker.spy(EmailStrategy, "send")

    payload_update = {
        **payload,
        "titulo": "Notificacion actualizada",
        "destinatario": "update@example.com",
    }

    response = await client.put(
        f"/notifications/{notification_id}",
        headers=headers,
        json=payload_update,
    )

    assert response.status_code == 200
    assert response.json()["titulo"] == payload_update["titulo"]
    assert response.json()["destinatario"] == payload_update["destinatario"]

    spy_validate.assert_called_once()
    spy_send.assert_not_called()
