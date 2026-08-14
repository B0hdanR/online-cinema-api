import pytest
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from src.modules.movies.models import MovieModel


@pytest.mark.asyncio
async def test_get_movie_by_id_success(client, db_session, seed_database):
    """
    Test that the `/movies/{movie_id}` endpoint returns the correct movie details
    when a valid movie ID is provided.
    """
    stmt_movie = select(MovieModel).where(MovieModel.id == 1)
    result_movie = await db_session.execute(stmt_movie)
    movie = result_movie.scalars().first()
    assert movie is not None

    response = await client.get(f"/movies/{movie.id}/")

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["id"] == movie.id
    assert response_data["name"] == movie.name
    assert response_data["year"] == movie.year
    assert response_data["time"] == movie.time
    assert response_data["imdb"] == movie.imdb

    assert response_data["certification"]["name"] == "PG-13"
    assert len(response_data["genres"]) == 3
    assert len(response_data["directors"]) == 1
    assert len(response_data["stars"]) == 2


@pytest.mark.asyncio
async def test_get_movie_by_id_not_found(client):
    """
    Test that the `/movies/{movie_id}` endpoint returns a 404 error
    when a movie with the given ID does not exist.
    """
    movie_id = 3

    response = await client.get(f"/movies/{movie_id}/")
    assert response.status_code == 404

    response_data = response.json()
    assert response_data == {"detail": "Movie not found."}


@pytest.mark.asyncio
async def test_get_movies_empty_database(client):
    """
    Test that the `/movies/` endpoint returns a 404 error when the database is empty.
    """
    response = await client.get("/movies/")
    assert response.status_code == 404

    expected_detail = {"detail": "No movies found."}
    assert response.json() == expected_detail


@pytest.mark.asyncio
async def test_get_movies_default_pagination(client, seed_database):
    """
    Test the `/movies/` endpoint with default pagination parameters.
    """
    response = await client.get("/movies/")
    assert response.status_code == 200

    response_data = response.json()

    assert len(response_data["movies"]) == 10
    assert response_data["total_items"] > 0
    assert response_data["total_pages"] > 0

    assert response_data["prev_page"] is None
    if response_data["total_pages"] > 1:
        assert response_data["next_page"] is not None


@pytest.mark.asyncio
async def test_get_movies_custom_pagination(client, seed_database):
    """
    Test the `/movies/` endpoint with custom pagination parameters.
    """
    page = 3
    per_page = 5

    response = await client.get(f"/movies/?page={page}&per_page={per_page}")
    assert response.status_code == 200

    response_data = response.json()

    assert len(response_data["movies"]) == per_page
    assert response_data["total_items"] > 0
    assert response_data["total_pages"] > 0

    if page > 1:
        assert response_data["prev_page"] == f"/movies/?page={page - 1}&per_page={per_page}&ordering=id_desc"

    if page < response_data["total_pages"]:
        assert (
            response_data["next_page"] == f"/movies/?page={page + 1}&per_page={per_page}&ordering=id_desc"
        )
    else:
        assert response_data["next_page"] is None


@pytest.mark.asyncio
@pytest.mark.parametrize("page, per_page, detail", [
    (0, 10, "Input should be greater than or equal to 1"),
    (1, 0, "Input should be greater than or equal to 1"),
    (0, 0, "Input should be greater than or equal to 1"),
])
async def test_get_movies_invalid_pagination(client, page, per_page, detail):
    """
    Test the `/movies/` endpoint with invalid `page` and `per_page` parameters.
    """
    response = await client.get(f"/movies/?page={page}&per_page={per_page}")

    assert response.status_code == 422

    response_data = response.json()
    assert "detail" in response_data

    assert any(detail in error["msg"] for error in response_data["detail"])


@pytest.mark.asyncio
async def test_get_movies_page_out_of_range(client, seed_database):
    """
    Test the `/movies/` endpoint with the `page` value out of range.
    """
    response = await client.get("/movies/?page=100&per_page=10")

    assert response.status_code == 404
    assert response.json()["detail"] == "No movies found."


@pytest.mark.asyncio
async def test_get_movies_maximum_allowed_per_page(client, seed_database):
    """
    Test the `/movies/` endpoint with the maximum allowed `per_page` value.
    """
    response = await client.get("/movies/?page=1&per_page=20")

    assert response.status_code == 200

    response_data = response.json()
    assert "movies" in response_data
    assert len(response_data["movies"]) <= 20


@pytest.mark.asyncio
async def test_get_movies_page_exceeds_maximum(client, db_session, seed_database):
    """
    Test the `/movies/` endpoint with a page number that exceeds the maximum.
    """
    per_page = 10

    count_stmt = select(func.count(MovieModel.id))
    result = await db_session.execute(count_stmt)
    total_movies = result.scalar_one()

    max_page = (total_movies + per_page - 1) // per_page

    response = await client.get(f"/movies/?page={max_page + 1}&per_page={per_page}")
    assert response.status_code == 404

    response_data = response.json()
    assert "detail" in response_data


@pytest.mark.asyncio
async def test_get_movies_ordering_id_desc_by_default(client, db_session, seed_database):
    """
    Test that movies are returned sorted by `id` in descending order by default.
    """
    response = await client.get("/movies/?page=1&per_page=10")

    assert response.status_code == 200

    response_data = response.json()

    stmt = select(MovieModel).order_by(MovieModel.id.desc()).limit(10)
    result = await db_session.execute(stmt)
    expected_movies = result.scalars().all()

    expected_movie_ids = [movie.id for movie in expected_movies]
    returned_movie_ids = [movie["id"] for movie in response_data["movies"]]

    assert returned_movie_ids == expected_movie_ids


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
async def test_get_movies_ordering(client, seed_database, ordering, expected_first):
    """
    Test that the `/movies/` endpoint returns movies according to the
    specified ordering parameter.
    """
    response = await client.get(f"/movies/?ordering={ordering}")

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["movies"][0]["name"] == expected_first


@pytest.mark.asyncio
async def test_get_movies_filter_by_year(client, seed_database):
    """
    Test that the `/movies/` endpoint returns only movies matching
    the specified release year.
    """
    response = await client.get("/movies/?year=2014")

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["total_items"] == 2
    assert all(movie["year"] == 2014 for movie in response_data["movies"])


@pytest.mark.asyncio
async def test_get_movies_filter_by_min_imdb(client, seed_database):
    """
    Test that the `/movies/` endpoint returns only movies with an IMDb
    rating greater than or equal to the specified minimum value.
    """
    response = await client.get("/movies/?min_imdb=8.5")

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["total_items"] == 6

    assert all(movie["imdb"] >= 8.5 for movie in response_data["movies"])


@pytest.mark.asyncio
async def test_get_movies_filter_by_max_imdb(client, seed_database):
    """
    Test that the `/movies/` endpoint returns only movies with an IMDb
    rating less than or equal to the specified maximum value.
    """
    response = await client.get("/movies/?max_imdb=8.0")

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["total_items"] == 6

    assert all(movie["imdb"] <= 8.0 for movie in response_data["movies"])


@pytest.mark.asyncio
async def test_get_movies_filter_by_imdb_range(client, seed_database):
    """
    Test that the `/movies/` endpoint returns only movies whose IMDb
    rating falls within the specified range.
    """
    response = await client.get("/movies/?min_imdb=8.5&max_imdb=8.8")

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["total_items"] == 4

    assert all(8.5 <= movie["imdb"] <= 8.8 for movie in response_data["movies"])


@pytest.mark.asyncio
async def test_create_movie_success(client, db_session, seed_movie_dependencies):
    """
    Test that the `/movies/` endpoint successfully creates a movie
    with valid movie data and related entities.
    """
    deps = seed_movie_dependencies

    movie_data = {
        "name": "Inception",
        "year": 2010,
        "time": 148,
        "imdb": 8.8,
        "votes": 2_400_000,
        "meta_score": 74,
        "gross": 829895144,
        "description": "A thief who steals corporate secrets "
                       "through dream-sharing technology.",
        "price": "9.99",
        "certification_id": deps["pg13"].id,
        "genre_ids": [
            deps["action"].id,
            deps["sci"].id,
        ],
        "director_ids": [
            deps["nolan"].id,
        ],
        "star_ids": [
            deps["dicaprio"].id,
            deps["page"].id,
        ],
    }

    response = await client.post("/movies/", json=movie_data)
    assert response.status_code == 201

    response_data = response.json()

    assert response_data["name"] == movie_data["name"]
    assert response_data["year"] == movie_data["year"]
    assert response_data["time"] == movie_data["time"]
    assert response_data["imdb"] == movie_data["imdb"]
    assert response_data["votes"] == movie_data["votes"]
    assert response_data["description"] == movie_data["description"]

    assert "id" in response_data
    assert "uuid" in response_data

    assert response_data["certification"]["id"] == movie_data["certification_id"]

    assert {genre["id"] for genre in response_data["genres"]} == set(movie_data["genre_ids"])

    assert {director["id"] for director in response_data["directors"]} == set(
        movie_data["director_ids"]
    )

    assert {star["id"] for star in response_data["stars"]} == set(movie_data["star_ids"])

    stmt = select(MovieModel).where(
        MovieModel.name == movie_data["name"],
        MovieModel.year == movie_data["year"],
        MovieModel.time == movie_data["time"],
    )

    result = await db_session.execute(stmt)
    created_movie = result.scalar_one_or_none()

    assert created_movie is not None
    assert created_movie.name == movie_data["name"]


@pytest.mark.asyncio
async def test_create_movie_duplicate(client, db_session, seed_database):
    """
    Test that the `/movies/` endpoint returns a 409 error when attempting
    to create a movie with the same unique fields as an existing movie.
    """
    stmt = (
        select(MovieModel)
        .options(
            selectinload(MovieModel.certification),
            selectinload(MovieModel.genres),
            selectinload(MovieModel.directors),
            selectinload(MovieModel.stars),
        )
        .limit(1)
    )
    result = await db_session.execute(stmt)
    existing_movie = result.scalars().first()
    assert existing_movie is not None

    movie_data = {
        "name": existing_movie.name,
        "year": existing_movie.year,
        "time": existing_movie.time,
        "imdb": 8.8,
        "votes": 2400000,
        "meta_score": 74,
        "gross": 829895144,
        "description": "A thief who steals corporate secrets through dream-sharing "
                       "technology is given the inverse task of planting an idea into a CEO's mind.",
        "price": "9.99",
        "certification_id": existing_movie.certification.id,
        "genre_ids": [genre.id for genre in existing_movie.genres],
        "director_ids": [director.id for director in existing_movie.directors],
        "star_ids": [star.id for star in existing_movie.stars],
    }

    response = await client.post("/movies/", json=movie_data)
    assert response.status_code == 409

    response_data = response.json()
    assert response_data["detail"] == f"Movie '{existing_movie.name}' already exists."


@pytest.mark.asyncio
async def test_create_movie_year_too_far_in_future(client, seed_movie_dependencies):
    """
    Test that the `/movies/` endpoint rejects a movie whose release year
    exceeds the allowed future limit.
    """
    deps = seed_movie_dependencies

    movie_data = {
        "name": "Inception",
        "year": 3000,
        "time": 148,
        "imdb": 8.8,
        "votes": 2_400_000,
        "meta_score": 74,
        "gross": 829895144,
        "description": "A thief who steals corporate secrets "
        "through dream-sharing technology.",
        "price": "9.99",
        "certification_id": deps["pg13"].id,
        "genre_ids": [
            deps["action"].id,
            deps["sci"].id,
        ],
        "director_ids": [
            deps["nolan"].id,
        ],
        "star_ids": [
            deps["dicaprio"].id,
            deps["page"].id,
        ],
    }

    response = await client.post("/movies/", json=movie_data)

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_movie_missing_required_field(client, seed_movie_dependencies):
    """
    Test that the `/movies/` endpoint returns a 422 error when required
    movie fields are missing from the request.
    """
    deps = seed_movie_dependencies

    movie_data = {
        "name": "Inception",
        "gross": 829895144,
        "description": "A thief who steals corporate secrets "
        "through dream-sharing technology.",
        "price": "9.99",
        "certification_id": deps["pg13"].id,
        "genre_ids": [
            deps["action"].id,
            deps["sci"].id,
        ],
        "director_ids": [
            deps["nolan"].id,
        ],
        "star_ids": [
            deps["dicaprio"].id,
            deps["page"].id,
        ],
    }

    response = await client.post("/movies/", json=movie_data)

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_update_movie_success(client, db_session, seed_database):
    """
    Test the `/movies/{movie_id}/` endpoint for successfully updating a movie's details.
    """
    stmt = select(MovieModel).limit(1)
    result = await db_session.execute(stmt)
    movie = result.scalars().first()
    assert movie is not None

    movie_id = movie.id
    update_data = {
        "name": "Inception Updated",
        "meta_score": 95,
    }

    response = await client.patch(f"/movies/{movie_id}/", json=update_data)
    assert response.status_code == 200

    response_data = response.json()

    assert response_data["id"] == movie.id
    assert response_data["name"] == "Inception Updated"
    assert response_data["meta_score"] == 95

    await db_session.rollback()

    stmt_check = select(MovieModel).where(MovieModel.id == movie_id)
    result_check = await db_session.execute(stmt_check)
    updated_movie = result_check.scalars().first()

    assert updated_movie.name == update_data["name"]
    assert updated_movie.meta_score == update_data["meta_score"]


@pytest.mark.asyncio
async def test_update_movie_relations(client, db_session, seed_database, new_movie_dependencies):
    """
    Test that the `/movies/{movie_id}/` endpoint successfully updates
    a movie's certification, genres, directors, and stars.
    """
    stmt = select(MovieModel).limit(1)
    result = await db_session.execute(stmt)
    movie = result.scalars().first()

    assert movie is not None

    deps = new_movie_dependencies

    update_data = {
        "certification_id": deps["a12"].id,
        "genre_ids": [deps["suspense"].id],
        "director_ids": [deps["nolan_edward"].id],
        "star_ids": [deps["gordon_levitt"].id],
    }

    response = await client.patch(f"/movies/{movie.id}/", json=update_data)

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["certification"]["id"] == deps["a12"].id

    assert {genre["id"] for genre in response_data["genres"]} == {deps["suspense"].id}

    assert {director["id"] for director in response_data["directors"]} == {deps["nolan_edward"].id}

    assert {star["id"] for star in response_data["stars"]} == {deps["gordon_levitt"].id}


@pytest.mark.asyncio
async def test_update_movie_duplicate(client, db_session, seed_database):
    """
    Test that the `/movies/{movie_id}/` endpoint returns a 409 error
    when updating a movie would create a duplicate movie.
    """
    stmt_first = select(MovieModel).where(MovieModel.id == 1)
    result_first = await db_session.execute(stmt_first)
    first_movie = result_first.scalars().first()
    assert first_movie is not None

    stmt_second = select(MovieModel).where(MovieModel.id == 2)
    result_second = await db_session.execute(stmt_second)
    second_movie = result_second.scalars().first()
    assert second_movie is not None

    first_movie_id = first_movie.id

    response = await client.patch(f"/movies/{first_movie_id}/",
        json={
            "name": second_movie.name,
            "year": second_movie.year,
            "time": second_movie.time,
        },
    )

    assert response.status_code == 409

    response_data = response.json()
    assert response_data["detail"] == "Movie already exists."


@pytest.mark.asyncio
async def test_update_movie_genre_not_found(client, db_session, seed_database):
    """
    Test that the `/movies/{movie_id}/` endpoint returns a 404 error
    when one or more specified genres do not exist.
    """
    stmt = select(MovieModel).where(MovieModel.id == 1)
    result = await db_session.execute(stmt)
    movie = result.scalars().first()
    assert movie is not None

    response = await client.patch(
        f"/movies/{movie.id}/",
        json={
            "genre_ids": [999999],
        },
    )

    assert response.status_code == 404

    assert response.json() == {
        "detail": "One or more genres were not found.",
    }


@pytest.mark.asyncio
async def test_update_movie_certification_not_found(client, db_session, seed_database):
    """
    Test that the `/movies/{movie_id}/` endpoint returns a 404 error
    when the specified certification does not exist.
    """
    stmt = select(MovieModel).where(MovieModel.id == 1)
    result = await db_session.execute(stmt)
    movie = result.scalars().first()
    assert movie is not None

    response = await client.patch(
        f"/movies/{movie.id}/",
        json={
            "certification_id": 999999,
        },
    )

    assert response.status_code == 404

    assert response.json() == {
        "detail": "Certification not found.",
    }


@pytest.mark.asyncio
async def test_update_movie_director_not_found(client, db_session, seed_database):
    """
    Test that the `/movies/{movie_id}/` endpoint returns a 404 error
    when one or more specified directors do not exist.
    """
    stmt = select(MovieModel).where(MovieModel.id == 1)
    result = await db_session.execute(stmt)
    movie = result.scalars().first()
    assert movie is not None

    response = await client.patch(
        f"/movies/{movie.id}/",
        json={
            "director_ids": [999999],
        },
    )

    assert response.status_code == 404

    assert response.json() == {
        "detail": "One or more directors were not found.",
    }


@pytest.mark.asyncio
async def test_update_movie_star_not_found(client, db_session, seed_database):
    """
    Test that the `/movies/{movie_id}/` endpoint returns a 404 error
    when one or more specified stars do not exist.
    """
    stmt = select(MovieModel).where(MovieModel.id == 1)
    result = await db_session.execute(stmt)
    movie = result.scalars().first()
    assert movie is not None

    response = await client.patch(
        f"/movies/{movie.id}/",
        json={
            "star_ids": [999999],
        },
    )

    assert response.status_code == 404

    assert response.json() == {
        "detail": "One or more stars were not found.",
    }


@pytest.mark.asyncio
async def test_update_movie_not_found(client):
    """
    Test the `/movies/{movie_id}/` endpoint with a non-existent movie ID.
    """
    non_existent_id = 99999
    update_data = {
        "name": "Non-existent Movie",
        "score": 60.0
    }

    response = await client.patch(f"/movies/{non_existent_id}/", json=update_data)
    assert response.status_code == 404

    response_data = response.json()
    assert response_data["detail"] == "Movie not found."


@pytest.mark.asyncio
async def test_delete_movie_success(client, db_session, seed_database):
    """
    Test the `/movies/{movie_id}/` endpoint for successful movie deletion.
    """
    stmt = select(MovieModel).limit(1)
    result = await db_session.execute(stmt)
    movie = result.scalars().first()
    assert movie is not None

    movie_id = movie.id

    response = await client.delete(f"/movies/{movie_id}/")

    assert response.status_code == 204

    stmt_check = select(MovieModel).where(MovieModel.id == movie_id)
    result_check = await db_session.execute(stmt_check)
    deleted_movie = result_check.scalars().first()
    assert deleted_movie is None


@pytest.mark.asyncio
async def test_delete_movie_not_found(client):
    """
    Test the `/movies/{movie_id}/` endpoint with a non-existent movie ID.
    """
    non_existent_id = 99999

    response = await client.delete(f"/movies/{non_existent_id}/")
    assert response.status_code == 404

    response_data = response.json()
    assert response_data["detail"] == "Movie not found."
