from sqlalchemy import insert, select, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.users.models import UserGroupModel, UserGroupEnum


class UserGroupSeeder:
    """Seeds USER, MODERATOR and ADMIN groups."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def seed(self) -> None:
        stmt = select(func.count(UserGroupModel.id))
        result = await self.db.execute(stmt)

        if result.scalar():
            print("  = user groups already seeded, skipping")
            return

        groups = [{"name": group.value} for group in UserGroupEnum]

        await self.db.execute(insert(UserGroupModel).values(groups))
        await self.db.commit()

        print(f"  + {len(groups)} user groups added")
