from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class UpsertMovieRatingRequest(BaseModel):
    rating: Literal[-1, 0, 1]
    source: str = Field(default="manual", min_length=1, max_length=32)


class MovieRatingResponse(BaseModel):
    value: Literal[-1, 0, 1]
    source: str
    updatedAt: datetime


class UpsertMovieRatingResponse(BaseModel):
    movieId: str
    rating: MovieRatingResponse


class RemoveMovieRatingResponse(BaseModel):
    ok: bool


class MovieUserStateResponse(BaseModel):
    movieId: str
    inWatchlist: bool
    rating: MovieRatingResponse | None = None
