import pytest
from sqlalchemy import select

from src.modules.users.models import UserModel, UserGroupModel, UserGroupEnum
from src.security.jwt import jwt_manager
from src.modules.movies.models import MovieModel
from src.modules.favorites.models import FavoriteModel


async def _favorite_first_n(client, db_session, auth_headers, n: int):
    """Add to favorite the first `n` movies (by id) from the seeded catalog."""
    stmt = select(MovieModel).order_by(MovieModel.id.asc()).limit(n)
    result = await db_session.execute(stmt)
    movies = result.scalars().all()

    for movie in movies:
        response = await client.post(f"/favorites/{movie.id}/", headers=auth_headers)
        assert response.status_code == 201

    return movies


@pytest.mark.asyncio
async def test_add_to_favorites_success(client, db_session, active_user, auth_headers, sample_movie):
    """
    Test that the `/favorites/{movie_id}/` endpoint successfully adds
    a movie to the authenticated user's favorites.
    """
    response = await client.post(f"/favorites/{sample_movie.id}/", headers=auth_headers)

    assert response.status_code == 201

    response_data = response.json()
    assert response_data["message"] == "Movie added to favorites."

    stmt = select(FavoriteModel).where(
        FavoriteModel.user_id == active_user.id,
        FavoriteModel.movie_id == sample_movie.id,
    )
    result = await db_session.execute(stmt)
    favorite = result.scalars().first()
    assert favorite is not None


@pytest.mark.asyncio
async def test_add_to_favorites_movie_not_found(client, auth_headers):
    """
    Test that the `/favorites/{movie_id}/` endpoint returns a 404 error
    when the movie does not exist.
    """
    movie_id = 99999

    response = await client.post(f"/favorites/{movie_id}/", headers=auth_headers)

    assert response.status_code == 404

    response_data = response.json()
    assert response_data["detail"] == "Movie not found."


@pytest.mark.asyncio
async def test_add_to_favorites_invalid_movie_id_type(client, auth_headers):
    """
    Test that the `/favorites/{movie_id}/` endpoint returns a 422 error
    when `movie_id` is not a valid integer.
    """
    response = await client.post("/favorites/not-an-id/", headers=auth_headers)

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_add_to_favorites_already_exists(client, auth_headers, sample_movie):
    """
    Test that the `/favorites/{movie_id}/` endpoint returns a 409 error
    when the movie is already in the user's favorites.
    """
    first_response = await client.post(f"/favorites/{sample_movie.id}/", headers=auth_headers)
    assert first_response.status_code == 201

    second_response = await client.post(f"/favorites/{sample_movie.id}/", headers=auth_headers)
    assert second_response.status_code == 409

    response_data = second_response.json()
    assert response_data["detail"] == "Movie is already in favorites."


@pytest.mark.asyncio
async def test_add_to_favorites_no_auth_header(client, sample_movie):
    """
    Test that the `/favorites/{movie_id}/` endpoint returns a 401 error
    when no Authorization header is provided.
    """
    response = await client.post(f"/favorites/{sample_movie.id}/")

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_add_to_favorites_invalid_token(client, sample_movie):
    """
    Test that the `/favorites/{movie_id}/` endpoint returns a 401 error
    when the provided access token cannot be decoded.
    """
    response = await client.post(
        f"/favorites/{sample_movie.id}/",
        headers={"Authorization": "Bearer not-a-real-token"},
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_add_to_favorites_inactive_user(client, db_session, seed_user_groups, sample_movie):
    """
    Test that the `/favorites/{movie_id}/` endpoint returns a 403 error
    when the token belongs to a not-yet-activated user.
    """
    stmt = select(UserGroupModel).where(UserGroupModel.name == UserGroupEnum.USER)
    result = await db_session.execute(stmt)
    group = result.scalars().first()

    user = UserModel(email="inactive@example.com", group_id=group.id)
    user.password = "Inactive12345inactive!"
    user.is_active = False
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    token = jwt_manager.create_access_token(subject=str(user.id))

    response = await client.post(
        f"/favorites/{sample_movie.id}/",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403
    assert response.json() == {"detail": "User account is not activated."}


@pytest.mark.asyncio
async def test_remove_from_favorites_success(client, db_session, active_user, auth_headers, sample_movie):
    """
    Test that the `/favorites/{movie_id}/` endpoint successfully removes
    a movie from the authenticated user's favorites.
    """
    await client.post(f"/favorites/{sample_movie.id}/", headers=auth_headers)

    response = await client.delete(f"/favorites/{sample_movie.id}/", headers=auth_headers)
    assert response.status_code == 204

    stmt = select(FavoriteModel).where(
        FavoriteModel.user_id == active_user.id,
        FavoriteModel.movie_id == sample_movie.id,
    )
    result = await db_session.execute(stmt)
    favorite = result.scalars().first()
    assert favorite is None


@pytest.mark.asyncio
async def test_remove_from_favorites_not_found(client, auth_headers, sample_movie):
    """
    Test that the `/favorites/{movie_id}/` endpoint returns a 404 error
    when the movie exists but was not added to favorites.
    """
    response = await client.delete(f"/favorites/{sample_movie.id}/", headers=auth_headers)

    assert response.status_code == 404
    assert response.json() == {"detail": "Movie not found in favorites."}


@pytest.mark.asyncio
async def test_remove_from_favorites_only_own(client, auth_headers, other_auth_headers, sample_movie):
    """
    Test that the `/favorites/{movie_id}/` endpoint returns a 404 error
    when a user attempts to remove another user's favorite.
    """
    add_response = await client.post(f"/favorites/{sample_movie.id}/", headers=auth_headers)
    assert add_response.status_code == 201

    response = await client.delete(f"/favorites/{sample_movie.id}/", headers=other_auth_headers)
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_remove_from_favorites_no_auth_header(client, sample_movie):
    """
    Test that the `/favorites/{movie_id}/` endpoint returns a 401 error
    when no Authorization header is provided.
    """
    response = await client.delete(f"/favorites/{sample_movie.id}/")

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_favorites_empty(client, auth_headers):
    """
    Test that the `/favorites/` endpoint returns a 404 error when the
    authenticated user has no favorite movies.
    """
    response = await client.get("/favorites/", headers=auth_headers)

    assert response.status_code == 404
    assert response.json() == {"detail": "No favorite movies found."}


@pytest.mark.asyncio
async def test_get_favorites_requires_auth(client):
    """
    Test that the `/favorites/` endpoint returns a 401 error when no
    Authorization header is provided.
    """
    response = await client.get("/favorites/")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_favorites_invalid_token(client):
    """
    Test that the `/favorites/` endpoint returns a 401 error when the
    provided access token cannot be decoded.
    """
    response = await client.get(
        "/favorites/", headers={"Authorization": "Bearer not-a-real-token"}
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_favorites_default_pagination(client, db_session, active_user, auth_headers, seed_database):
    """
    Test the `/favorites/` endpoint with default pagination parameters.
    """
    favorite = await _favorite_first_n(client, db_session, auth_headers, 12)

    response = await client.get("/favorites/", headers=auth_headers)
    assert response.status_code == 200

    response_data = response.json()

    assert len(response_data["items"]) == 10
    assert response_data["total_items"] == len(favorite)
    assert response_data["total_pages"] > 0

    assert response_data["prev_page"] is None
    if response_data["total_pages"] > 1:
        assert response_data["next_page"] is not None


@pytest.mark.asyncio
async def test_get_favorites_custom_pagination(client, db_session, active_user, auth_headers, seed_database):
    """
    Test the `/favorites/` endpoint with custom pagination parameters,
    including correctly formed `prev_page`/`next_page` links.
    """
    await _favorite_first_n(client, db_session, auth_headers, 12)

    page = 2
    per_page = 5

    response = await client.get(f"/favorites/?page={page}&per_page={per_page}", headers=auth_headers)
    assert response.status_code == 200

    response_data = response.json()
    assert len(response_data["items"]) == per_page
    assert response_data["total_items"] > 0
    assert response_data["total_pages"] > 0

    if page > 1:
        assert response_data["prev_page"] == f"/favorites/?page={page - 1}&per_page={per_page}&ordering=id_desc"

    if page < response_data["total_pages"]:
        assert response_data["next_page"] == f"/favorites/?page={page + 1}&per_page={per_page}&ordering=id_desc"
    else:
        assert response_data["next_page"] is None


@pytest.mark.asyncio
async def test_get_favorites_page_exceeds_maximum(client, db_session, active_user, auth_headers, seed_database):
    """
    Test the `/favorites/` endpoint with a page number that exceeds the
    maximum available page.
    """
    favorite = await _favorite_first_n(client, db_session, auth_headers, 5)

    per_page = 10
    max_page = (len(favorite) + per_page - 1) // per_page

    response = await client.get(
        f"/favorites/?page={max_page + 1}&per_page={per_page}", headers=auth_headers
    )

    assert response.status_code == 404

    response_data = response.json()
    assert "detail" in response_data


@pytest.mark.asyncio
@pytest.mark.parametrize("page, per_page, detail", [
    (0, 10, "Input should be greater than or equal to 1"),
    (1, 0, "Input should be greater than or equal to 1"),
    (0, 0, "Input should be greater than or equal to 1"),
])
async def test_get_favorites_invalid_pagination(client, auth_headers, page, per_page, detail):
    """
    Test the `/favorites/` endpoint with invalid `page` and `per_page`
    parameters.
    """
    response = await client.get(
        f"/favorites/?page={page}&per_page={per_page}", headers=auth_headers
    )

    assert response.status_code == 422

    response_data = response.json()
    assert "detail" in response_data

    assert any(detail in error["msg"] for error in response_data["detail"])


@pytest.mark.asyncio
async def test_get_favorites_only_own(client, db_session, auth_headers, other_auth_headers, seed_database):
    """
    Test that the `/favorites/` endpoint only ever returns the
    authenticated user's own favorites, never another user's.
    """
    await _favorite_first_n(client, db_session, auth_headers, 3)

    response = await client.get("/favorites/", headers=other_auth_headers)
    assert response.status_code == 404

    response_data = response.json()
    assert response_data["detail"] == "No favorite movies found."


@pytest.mark.asyncio
async def test_get_favorites_filter_by_year(client, db_session, auth_headers, seed_database):
    """
    Test that the `/favorites/` endpoint returns only favorite movies
    matching the specified release year.
    """
    stmt = select(MovieModel).where(MovieModel.year == 2014)
    result = await db_session.execute(stmt)
    movies_2014 = result.scalars().all()
    assert len(movies_2014) >= 1

    for movie in movies_2014:
        await client.post(f"/favorites/{movie.id}/", headers=auth_headers)

    stmt = select(MovieModel).where(MovieModel.year != 2014).limit(1)
    result = await db_session.execute(stmt)
    other_movie = result.scalars().first()
    await client.post(f"/favorites/{other_movie.id}/", headers=auth_headers)

    response = await client.get("/favorites/?year=2014", headers=auth_headers)
    assert response.status_code == 200

    response_data = response.json()
    assert response_data["total_items"] == len(movies_2014)
    assert all(item["movies"]["year"] == 2014 for item in response_data["items"])


@pytest.mark.asyncio
async def test_get_favorites_filter_by_imdb_range(client, db_session, auth_headers, seed_database):
    """
    Test that the `/favorites/` endpoint returns only favorite movies
    whose IMDb rating falls within the specified range.
    """
    stmt = select(MovieModel)
    result = await db_session.execute(stmt)
    all_movies = result.scalars().all()

    for movie in all_movies:
        await client.post(f"/favorites/{movie.id}/", headers=auth_headers)

    expected = [m for m in all_movies if 8.5 <= m.imdb <= 8.8]

    response = await client.get("/favorites/?min_imdb=8.5&max_imdb=8.8", headers=auth_headers)
    assert response.status_code == 200

    response_data = response.json()
    assert response_data["total_items"] == len(expected)
    assert all(8.5 <= item["movies"]["imdb"] <= 8.8 for item in response_data["items"])


@pytest.mark.asyncio
async def test_get_favorites_search_by_title(client, db_session, auth_headers, seed_database):
    """
    Test that the `/favorites/` endpoint returns only favorite movies
    whose title matches the search query.
    """
    stmt = select(MovieModel)
    result = await db_session.execute(stmt)
    all_movies = result.scalars().all()

    for movie in all_movies:
        await client.post(f"/favorites/{movie.id}/", headers=auth_headers)

    response = await client.get("/favorites/?search=dark knight", headers=auth_headers)
    assert response.status_code == 200

    response_data = response.json()
    assert response_data["total_items"] == 1
    assert response_data["items"][0]["movies"]["name"] == "The Dark Knight"


@pytest.mark.asyncio
async def test_get_favorites_search_no_match(client, auth_headers, sample_movie):
    """
    Test that the `/favorites/` endpoint returns a 404 error when the
    search query matches none of the user's favorite movies.
    """
    await client.post(f"/favorites/{sample_movie.id}/", headers=auth_headers)

    response = await client.get("/favorites/?search=nonexisting-title", headers=auth_headers)
    assert response.status_code == 404
    assert response.json() == {"detail": "No favorite movies found."}


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "ordering, expected_first",
    [
        ("price_asc", "Titanic"),
        ("price_desc", "Oppenheimer"),
        ("year_asc", "Pulp Fiction"),
        ("year_desc", "Dune: Part Two"),
        ("imdb_asc", "Hereditary"),
        ("imdb_desc", "The Dark Knight"),
        ("votes_desc", "The Dark Knight"),
    ],
)
async def test_get_favorites_ordering(client, db_session, active_user, auth_headers, seed_database, ordering, expected_first):
    """
    Test that the `/favorites/` endpoint returns favorite movies
    according to the specified ordering parameter.
    """
    stmt = select(MovieModel)
    result = await db_session.execute(stmt)
    all_movies = result.scalars().all()

    for movie in all_movies:
        await client.post(f"/favorites/{movie.id}/", headers=auth_headers)

    response = await client.get(f"/favorites/?ordering={ordering}", headers=auth_headers)
    assert response.status_code == 200

    data = response.json()
    assert data["items"][0]["movies"]["name"] == expected_first
