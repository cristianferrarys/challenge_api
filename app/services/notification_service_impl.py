
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    NotificationNotFoundError,
    InvalidNotificationContentError,
)
from app.models.notification import Notification
from app.repositories.noti_repository import NotiRepository
from app.schemas.notification import NotiCreate, NotiUpdate
from app.services.notification_service import NotificationService
from app.strategies.strategy_registry import StrategyRegistry

class NotificationServiceImpl(NotificationService):

    def __init__(
        self,
        repository: NotiRepository,
        session: AsyncSession,
        registry: StrategyRegistry,
    ):
        self.repository = repository
        self.session = session
        self.registry= registry

    """metodo globar """
    async def _get_owned_notification(
            self,
            noti_id: UUID,
            user_id: UUID,
    ) -> Notification:
        noti = await self.repository.find_by_id_and_user_id(
            noti_id,
            user_id,
        )

        if noti is None:
            raise NotificationNotFoundError("Notificación no encontrada")
        return noti

    async def create(self, data: NotiCreate, user_id: UUID) -> Notification:

        strategy = self.registry.get_strategy(data.canal.value)
        notification = Notification(
            titulo=data.titulo,
            contenido=data.contenido,
            canal=strategy.channel,
            destinatario=data.destinatario,
            user_id=user_id,
        )
        strategy.validate(notification)

        async with self.session.begin():
            await self.repository.save(notification)
            await strategy.send(notification)
        return notification


    async def get_by_id(self, noti_id: UUID, user_id: UUID) -> Notification:
        return await self._get_owned_notification(
            noti_id,
            user_id,
        )

    async def update(
        self,
        noti_id: UUID,
        user_id: UUID,
        data: NotiUpdate,
    ) -> Notification:
        async with self.session.begin():
            noti = await self._get_owned_notification(
                noti_id,
                user_id,
            )
            changes = data.model_dump(exclude_unset=True)
            for field, value in changes.items():
                if value is None:
                    raise InvalidNotificationContentError(
                        f"{field} no puede ser null"
                    )
                setattr(noti, field, value)
            # Obtener la estrategia correspondiente
            strategy = self.registry.get_strategy(noti.canal)
            # Validar el estado actualizado
            strategy.validate(noti)
            await self.repository.save(noti)
        return noti


    async def get_my_notifications(
        self,
        user_id: UUID,
    ) -> list[Notification]:
        return await self.repository.get_by_user_id(user_id)


    async def delete(self, noti_id: UUID, user_id: UUID) -> None:
        async with self.session.begin():
            noti = await self._get_owned_notification(
                noti_id,
                user_id,
            )
            await self.repository.delete(noti)
