from typing import AsyncGenerator

import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy import select, insert
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.pool import StaticPool

from src.database.seeders.movies import MovieSeeder
from src.modules.movies.models import (
    CertificationModel,
    GenreModel,
    DirectorModel,
    StarModel,
    MovieModel,
)
from src.database.base import Base
from src.database.session import get_db
from src.main import app

from src.modules.users.models import UserModel, UserGroupModel, UserGroupEnum
from src.security.jwt import jwt_manager
from src.security.dependencies import get_email_service


@compiles(PG_UUID, "sqlite")
def _compile_pg_uuid_as_char(element, compiler, **kw):
    return "CHAR(32)"


TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(
    TEST_DATABASE_URL,
    poolclass=StaticPool,
)

TestSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


def pytest_configure(config):
    config.addinivalue_line("markers", "integration: Integration tests (DB + HTTP)")
    config.addinivalue_line("markers", "unit: Unit tests")


@pytest_asyncio.fixture(scope="function", autouse=True)
async def reset_db() -> AsyncGenerator[None, None]:
    """
    Create all tables before each test and drop them afterwards.
    Keeps every test isolated - no leftover data between tests.
    """
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
    async with TestSessionLocal() as session:
        yield session


@pytest_asyncio.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    A standalone session for setup/assertions inside a test, sharing the
    same in-memory SQLite database as the app (thanks to StaticPool).
    """
    async with TestSessionLocal() as session:
        yield session


class StubEmailService:
    """
    Records emails instead of sending them over SMTP.
    Tests can assert on `sent_activation_emails` to verify an email
    would have been sent, without needing MailHog running.
    """

    def __init__(self) -> None:
        self.sent_activation_emails: list[dict[str, str]] = []

    async def send_activation_email(self, to_email: str, activation_token: str) -> None:
        self.sent_activation_emails.append(
            {"to_email": to_email, "activation_token": activation_token}
        )


@pytest_asyncio.fixture(scope="function")
async def email_service_stub() -> StubEmailService:
    """A fresh StubEmailService instance per test."""
    return StubEmailService()


@pytest_asyncio.fixture(scope="function")
async def client(email_service_stub: StubEmailService) -> AsyncGenerator[AsyncClient, None]:
    """
    Async HTTP client wired to the FastAPI app, with:
    - `get_db` overridden to use the in-memory SQLite test database
    - `get_email_service` overridden to a stub (no real SMTP calls)
    """
    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_email_service] = lambda: email_service_stub

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as async_client:
        yield async_client

    app.dependency_overrides.clear()


@pytest_asyncio.fixture(scope="function")
async def seed_user_groups(db_session: AsyncSession) -> AsyncGenerator[AsyncSession, None]:
    """Seed USER, MODERATOR, ADMIN groups required before registration/login tests."""

    groups = [{"name": group.value} for group in UserGroupEnum]
    await db_session.execute(insert(UserGroupModel).values(groups))
    await db_session.commit()

    yield db_session


@pytest_asyncio.fixture(scope="function")
async def seed_database(db_session: AsyncSession) -> AsyncGenerator[AsyncSession, None]:
    """Seed movies and related entities from CSV."""

    seeder = MovieSeeder(db=db_session)
    await seeder.seed()

    yield db_session


@pytest_asyncio.fixture(scope="function")
async def active_user(db_session: AsyncSession, seed_user_groups) -> UserModel:
    """Create and persist an already-active user for authenticated endpoint tests."""

    stmt = select(UserGroupModel).where(UserGroupModel.name == UserGroupEnum.USER)
    result = await db_session.execute(stmt)
    group = result.scalars().first()

    user = UserModel(email="active@example.com", group_id=group.id)
    user.password = "Active12345active!"
    user.is_active = True

    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    return user


@pytest_asyncio.fixture(scope="function")
async def auth_headers(active_user: UserModel) -> dict[str, str]:
    """Authorization header with a valid access token for `active_user`."""

    token = jwt_manager.create_access_token(subject=str(active_user.id))
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def seed_movie_dependencies(
    db_session: AsyncSession,
) -> dict:
    pg13 = CertificationModel(
        name="PG-13",
    )

    pg = CertificationModel(
        name="PG"
    )

    action = GenreModel(
        name="Action",
    )

    drama = GenreModel(
        name="Drama",
    )

    sci = GenreModel(
        name="Sci-Fi",
    )

    nolan = DirectorModel(
        name="Christopher Nolan",
    )

    villeneuve = DirectorModel(
        name="Denis Villeneuve",
    )

    dicaprio = StarModel(
        name="Leonardo DiCaprio",
    )

    page = StarModel(
        name="Elliot Page",
    )

    chalamet = StarModel(
        name="Timothee Chalamet",
    )

    zendaya = StarModel(
        name="Zendaya",
    )

    db_session.add_all(
        [
            pg13,
            pg,
            action,
            drama,
            sci,
            nolan,
            villeneuve,
            dicaprio,
            page,
            chalamet,
            zendaya,
        ]
    )

    await db_session.commit()

    return {
        "pg13": pg13,
        "pg": pg,
        "action": action,
        "drama": drama,
        "sci": sci,
        "nolan": nolan,
        "villeneuve": villeneuve,
        "dicaprio": dicaprio,
        "page": page,
        "chalamet": chalamet,
        "zendaya": zendaya,
    }


@pytest_asyncio.fixture
async def new_movie_dependencies(
    db_session: AsyncSession,
) -> dict:
    a12 = CertificationModel(name="12A")
    suspense = GenreModel(name="Suspense")
    nolan_edward = DirectorModel(name="Christopher Edward Nolan")
    gordon_levitt = StarModel(name="Joseph Gordon-Levitt")

    db_session.add_all([
        a12,
        suspense,
        nolan_edward,
        gordon_levitt,
    ])

    await db_session.commit()

    return {
        "a12": a12,
        "suspense": suspense,
        "nolan_edward": nolan_edward,
        "gordon_levitt": gordon_levitt,
    }


@pytest_asyncio.fixture
async def sample_movie(db_session: AsyncSession, seed_database) -> MovieModel:
    """The first movie from the CSV-seeded catalog - handy for isolated
    add/remove-favorite tests that need an existing movie."""

    stmt = select(MovieModel).limit(1)
    result = await db_session.execute(stmt)
    movie = result.scalars().first()
    assert movie is not None

    return movie


@pytest_asyncio.fixture
async def other_active_user(db_session: AsyncSession, seed_user_groups) -> UserModel:
    """A second active user, for testing that favorites are scoped per-user."""

    stmt = select(UserGroupModel).where(UserGroupModel.name == UserGroupEnum.USER)
    group = (await db_session.execute(stmt)).scalars().first()

    user = UserModel(email="other@example.com", group_id=group.id)
    user.password = "Other12345other!"
    user.is_active = True

    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    return user


@pytest_asyncio.fixture
async def other_auth_headers(other_active_user: UserModel) -> dict[str, str]:
    """Authorization header with a valid access token for `other_active_user`."""

    token = jwt_manager.create_access_token(subject=str(other_active_user.id))
    return {"Authorization": f"Bearer {token}"}
