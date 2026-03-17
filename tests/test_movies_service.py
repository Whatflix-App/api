from datetime import UTC, datetime

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from src.db.client import Base
from src.db.models import MovieRating, User, WatchHistory, WatchlistItem
from src.modules.movies.movies_service import MoviesService
from src.modules.movies.movies_types import UpsertMovieRatingRequest


def make_session() -> Session:
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, autoflush=False, autocommit=False)()


def seed_user(db: Session, user_id: str = "usr_123") -> User:
    user = User(
        id=user_id,
        email="test@example.com",
        display_name="Test User",
        full_name="Test User",
        apple_sub="apple_sub_123",
        created_at=datetime.now(UTC),
    )
    db.add(user)
    db.commit()
    return user


def test_upsert_rating_creates_movie_rating() -> None:
    db = make_session()
    seed_user(db)
    service = MoviesService(db)

    response = service.upsert_rating(
        "usr_123",
        "603",
        UpsertMovieRatingRequest(rating=1, source="manual"),
    )

    stored = db.get(MovieRating, ("usr_123", "603"))
    history_rows = db.scalars(
        select(WatchHistory).where(
            WatchHistory.user_id == "usr_123",
            WatchHistory.movie_id == "603",
            WatchHistory.source == "rating",
        )
    ).all()
    assert stored is not None
    assert stored.rating == 1
    assert stored.source == "manual"
    assert len(history_rows) == 1
    assert history_rows[0].completed is True
    assert history_rows[0].progress_pct == 100
    assert response.movieId == "603"
    assert response.rating.value == 1


def test_upsert_rating_updates_existing_movie_rating() -> None:
    db = make_session()
    seed_user(db)
    db.add(
        MovieRating(
            user_id="usr_123",
            movie_id="603",
            rating=-1,
            source="seed",
            updated_at=datetime(2026, 3, 16, tzinfo=UTC),
        )
    )
    db.add(
        WatchHistory(
            id="whe_existingrating",
            user_id="usr_123",
            movie_id="603",
            watched_at=datetime(2026, 3, 16, tzinfo=UTC),
            completed=False,
            progress_pct=50,
            source="rating",
            created_at=datetime(2026, 3, 16, tzinfo=UTC),
        )
    )
    db.commit()
    service = MoviesService(db)

    response = service.upsert_rating(
        "usr_123",
        "603",
        UpsertMovieRatingRequest(rating=0, source="manual"),
    )

    stored = db.get(MovieRating, ("usr_123", "603"))
    history_rows = db.scalars(
        select(WatchHistory).where(
            WatchHistory.user_id == "usr_123",
            WatchHistory.movie_id == "603",
            WatchHistory.source == "rating",
        )
    ).all()
    assert stored is not None
    assert stored.rating == 0
    assert stored.source == "manual"
    assert len(history_rows) == 1
    assert history_rows[0].completed is True
    assert history_rows[0].progress_pct == 100
    assert response.rating.value == 0


def test_remove_rating_deletes_existing_movie_rating() -> None:
    db = make_session()
    seed_user(db)
    db.add(
        MovieRating(
            user_id="usr_123",
            movie_id="603",
            rating=1,
            source="manual",
            updated_at=datetime.now(UTC),
        )
    )
    db.add(
        WatchHistory(
            id="whe_ratingderived",
            user_id="usr_123",
            movie_id="603",
            watched_at=datetime.now(UTC),
            completed=True,
            progress_pct=100,
            source="rating",
            created_at=datetime.now(UTC),
        )
    )
    db.add(
        WatchHistory(
            id="whe_manual",
            user_id="usr_123",
            movie_id="603",
            watched_at=datetime.now(UTC),
            completed=True,
            progress_pct=100,
            source="manual",
            created_at=datetime.now(UTC),
        )
    )
    db.commit()
    service = MoviesService(db)

    response = service.remove_rating("usr_123", "603")

    remaining_history = db.scalars(
        select(WatchHistory).where(
            WatchHistory.user_id == "usr_123",
            WatchHistory.movie_id == "603",
        )
    ).all()
    assert response.ok is True
    assert db.get(MovieRating, ("usr_123", "603")) is None
    assert len(remaining_history) == 1
    assert remaining_history[0].source == "manual"


def test_get_user_state_combines_watchlist_and_rating() -> None:
    db = make_session()
    seed_user(db)
    db.add(
        WatchlistItem(
            user_id="usr_123",
            movie_id="603",
            added_at=datetime.now(UTC),
            notes=None,
            priority=None,
        )
    )
    db.add(
        MovieRating(
            user_id="usr_123",
            movie_id="603",
            rating=1,
            source="manual",
            updated_at=datetime.now(UTC),
        )
    )
    db.commit()
    service = MoviesService(db)

    response = service.get_user_state("usr_123", "603")

    assert response.movieId == "603"
    assert response.inWatchlist is True
    assert response.rating is not None
    assert response.rating.value == 1


def test_get_user_state_returns_null_rating_when_missing() -> None:
    db = make_session()
    seed_user(db)
    service = MoviesService(db)

    response = service.get_user_state("usr_123", "603")

    assert response.movieId == "603"
    assert response.inWatchlist is False
    assert response.rating is None
