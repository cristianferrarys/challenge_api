
from unittest.mock import AsyncMock


async def test_liveness(client):

    response = await client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {
        "status": "alive",
    }


async def test_readiness(client):

    response = await client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "database": "up",
    }


async def test_readiness_database_unavailable(
    client,
    mocker,
):

    mock_check = mocker.patch(
        "app.api.health.check_database",
        new_callable=AsyncMock,
        side_effect=ConnectionError(
            "Database unavailable"
        ),
    )

    response = await client.get("/health/ready")

    assert response.status_code == 503
    assert response.json() == {
        "status": "not_ready",
        "database": "down",
    }

    mock_check.assert_awaited_once()

    # Liveness debe seguir funcionando
    response = await client.get("/health/live")

    assert response.status_code == 200
