"""
Run all seeders to populate the database for local testing.
"""

import asyncio

from src.database.session import AsyncSessionLocal
from src.database.seeders.user_groups import UserGroupSeeder
from src.database.seeders.movies import MovieSeeder


async def main() -> None:
    async with AsyncSessionLocal() as session:
        print("Seeding user groups...")
        await UserGroupSeeder(session).seed()

        print("Seeding movies...")
        await MovieSeeder(session).seed()

    print("Done.")


if __name__ == "__main__":
    asyncio.run(main())
