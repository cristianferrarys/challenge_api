import asyncio
import logging

from app.core.config import settings
from app.core.database import SessionLocal, engine
from app.core.exceptions import UserAlreadyExistsError

from app.dependencies import get_strategy_registry

from app.repositories.user_repository_impl import UserRepositoryImpl
from app.repositories.noti_repository_impl import NotiRepositoryImpl

from app.services.user_service_impl import UserServiceImpl
from app.services.notification_service_impl import NotificationServiceImpl

from app.schemas.user import UserCreate
from app.schemas.notification import NotiCreate


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)

logger = logging.getLogger(__name__)


DEMO_USER = {
    "name": "Demo User",
    "email": "demo@example.com",
    "password": "Demo123456!",
}


DEMO_NOTIFICATIONS = [
    {
        "titulo": "Welcome Email",
        "contenido": "Bienvenido al sistema de notificaciones",
        "canal": "email",
        "destinatario": "demo@example.com",
    },
    {
        "titulo": "Welcome SMS",
        "contenido": "Bienvenido al sistema",
        "canal": "sms",
        "destinatario": "+5493875123456",
    },
    {
        "titulo": "Welcome Push",
        "contenido": "Tenes una nueva notificacion",
        "canal": "push",
        "destinatario": "device_token_12345678901234567890",
    },
]


def validate_environment() -> None:
    if (
        settings.app_env != "development"
        or engine.url.database != "challenge_db"
        or engine.url.username != "challenge"
        or engine.url.host not in (
            "localhost",
            "127.0.0.1",
            "postgres",
        )
    ):
        raise RuntimeError(
            "Seed is only allowed in the local development database"
        )


async def seed_user():
    async with SessionLocal() as session:
        repository = UserRepositoryImpl(session)

        existing = await repository.find_by_email(
            DEMO_USER["email"]
        )

        if existing:
            logger.info("Demo user already exists")
            return existing.id

    try:
        async with SessionLocal() as session:
            repository = UserRepositoryImpl(session)

            service = UserServiceImpl(
                repository=repository,
                session=session,
            )

            user = await service.create(
                UserCreate(**DEMO_USER)
            )

            logger.info("Demo user created")
            return user.id

    except UserAlreadyExistsError:
        async with SessionLocal() as session:
            repository = UserRepositoryImpl(session)

            user = await repository.find_by_email(
                DEMO_USER["email"]
            )

            if user is None:
                raise

            return user.id


async def seed_notifications(user_id) -> None:
    registry = get_strategy_registry()

    async with SessionLocal() as session:
        repository = NotiRepositoryImpl(session)

        notifications = await repository.get_by_user_id(
            user_id
        )

        existing = {
            (notification.titulo, notification.canal)
            for notification in notifications
        }

    for payload in DEMO_NOTIFICATIONS:

        key = (payload["titulo"], payload["canal"])

        if key in existing:
            logger.info(
                "Notification already exists: %s",
                payload["titulo"],
            )
            continue

        async with SessionLocal() as session:
            repository = NotiRepositoryImpl(session)

            service = NotificationServiceImpl(
                repository=repository,
                session=session,
                registry=registry,
            )

            await service.create(
                data=NotiCreate(**payload),
                user_id=user_id,
            )

            existing.add(key)

            logger.info(
                "Notification created: %s",
                payload["titulo"],
            )


async def main() -> None:
    try:
        validate_environment()

        logger.info("Starting database seed")

        user_id = await seed_user()

        await seed_notifications(user_id)

        logger.info("Database seed completed")

    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
