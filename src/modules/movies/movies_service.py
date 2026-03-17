from uuid import uuid4

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from src.db.models import MovieRating, WatchHistory, WatchlistItem
from src.modules.auth.auth_repo import AuthRepo
from src.modules.movies.movies_types import (
    MovieRatingResponse,
    MovieUserStateResponse,
    RemoveMovieRatingResponse,
    UpsertMovieRatingRequest,
    UpsertMovieRatingResponse,
)
from src.shared.errors.app_error import AppError
from src.shared.security.token import now_utc


class MoviesService:
    def __init__(self, db: Session):
        self.db = db
        self.auth_repo = AuthRepo(db)

    def upsert_rating(
        self,
        user_id: str,
        movie_id: str,
        payload: UpsertMovieRatingRequest,
    ) -> UpsertMovieRatingResponse:
        self._ensure_user_exists(user_id)

        rating = self.db.get(MovieRating, (user_id, movie_id))
        if rating is None:
            rating = MovieRating(
                user_id=user_id,
                movie_id=movie_id,
                rating=payload.rating,
                source=payload.source,
                updated_at=now_utc(),
            )
            self.db.add(rating)
        else:
            rating.rating = payload.rating
            rating.source = payload.source
            rating.updated_at = now_utc()

        self._ensure_rating_watch_history(user_id, movie_id)
        self.db.commit()
        self.db.refresh(rating)

        return UpsertMovieRatingResponse(
            movieId=movie_id,
            rating=self._to_rating_response(rating),
        )

    def remove_rating(self, user_id: str, movie_id: str) -> RemoveMovieRatingResponse:
        self._ensure_user_exists(user_id)

        rating = self.db.get(MovieRating, (user_id, movie_id))
        if rating is not None:
            self.db.delete(rating)

        self._remove_rating_watch_history(user_id, movie_id)
        self.db.commit()

        return RemoveMovieRatingResponse(ok=True)

    def get_user_state(self, user_id: str, movie_id: str) -> MovieUserStateResponse:
        self._ensure_user_exists(user_id)

        watchlist_item = self.db.get(WatchlistItem, (user_id, movie_id))
        rating = self.db.get(MovieRating, (user_id, movie_id))

        return MovieUserStateResponse(
            movieId=movie_id,
            inWatchlist=watchlist_item is not None,
            rating=self._to_rating_response(rating) if rating is not None else None,
        )

    def _ensure_user_exists(self, user_id: str) -> None:
        user = self.auth_repo.find_user_by_id(user_id)
        if user is None:
            raise AppError(
                code="USER_NOT_FOUND",
                message="User was not found",
                retryable=False,
                status_code=404,
            )

    def _ensure_rating_watch_history(self, user_id: str, movie_id: str) -> None:
        event = self.db.scalar(
            select(WatchHistory).where(
                WatchHistory.user_id == user_id,
                WatchHistory.movie_id == movie_id,
                WatchHistory.source == "rating",
            )
        )
        if event is None:
            timestamp = now_utc()
            event = WatchHistory(
                id=f"whe_{uuid4().hex[:16]}",
                user_id=user_id,
                movie_id=movie_id,
                watched_at=timestamp,
                completed=True,
                progress_pct=100,
                source="rating",
                created_at=timestamp,
            )
            self.db.add(event)
            return

        event.watched_at = now_utc()
        event.completed = True
        event.progress_pct = 100

    def _remove_rating_watch_history(self, user_id: str, movie_id: str) -> None:
        self.db.execute(
            delete(WatchHistory).where(
                WatchHistory.user_id == user_id,
                WatchHistory.movie_id == movie_id,
                WatchHistory.source == "rating",
            )
        )

    @staticmethod
    def _to_rating_response(rating: MovieRating) -> MovieRatingResponse:
        return MovieRatingResponse(
            value=rating.rating,
            source=rating.source,
            updatedAt=rating.updated_at,
        )
