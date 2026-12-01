import pytest

from tests.e2e.test_notifications import authenticate


@pytest.mark.parametrize(
    "canal, destinatario, contenido",
    [
        ("email", "email-invalido", "Mensaje de prueba"),
        ("sms", "123456789", "Mensaje de prueba"),
        ("sms", "+5493875123456", "A" * 161),
        ("push", "token-corto", "Mensaje de prueba"),
    ],
    ids=[
        "invalid-email",
        "invalid-phone",
        "invalid-sms-content",
        "invalid-push-token",
    ],
)
async def test_update_notification_invalid(
    client,
    canal,
    destinatario,
    contenido,
):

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

    original = response.json()
    notification_id = original["id"]

    response = await client.put(
        f"/notifications/{notification_id}",
        headers=headers,
        json={
            "titulo": "Notificacion actualizada",
            "contenido": contenido,
            "canal": canal,
            "destinatario": destinatario,
        },
    )

    assert response.status_code == 422

    # Verificar que los cambios no se persistieron
    response = await client.get(
        f"/notifications/{notification_id}",
        headers=headers,
    )

    assert response.status_code == 200

    for field in payload:
        assert response.json()[field] == original[field]
