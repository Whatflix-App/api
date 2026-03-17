from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session

from src.db.client import get_db
from src.middleware.auth_middleware import get_current_user_id
from src.modules.movies.movies_service import MoviesService
from src.modules.movies.movies_types import (
    MovieUserStateResponse,
    RemoveMovieRatingResponse,
    UpsertMovieRatingRequest,
    UpsertMovieRatingResponse,
)

router = APIRouter(prefix="/movies", tags=["movies"])


@router.put("/{movie_id}/rating", response_model=UpsertMovieRatingResponse)
def upsert_movie_rating(
    payload: UpsertMovieRatingRequest,
    movie_id: str = Path(min_length=1, max_length=64),
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> UpsertMovieRatingResponse:
    service = MoviesService(db)
    return service.upsert_rating(user_id, movie_id, payload)


@router.delete("/{movie_id}/rating", response_model=RemoveMovieRatingResponse)
def delete_movie_rating(
    movie_id: str = Path(min_length=1, max_length=64),
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> RemoveMovieRatingResponse:
    service = MoviesService(db)
    return service.remove_rating(user_id, movie_id)


@router.get("/{movie_id}/user-state", response_model=MovieUserStateResponse)
def get_movie_user_state(
    movie_id: str = Path(min_length=1, max_length=64),
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> MovieUserStateResponse:
    service = MoviesService(db)
    return service.get_user_state(user_id, movie_id)
