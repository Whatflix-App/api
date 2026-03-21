from src.modules.search.search_service import SearchService
from src.modules.search.search_types import SearchMovieQuery
from src.shared.clients.tmdb_client import TmdbCastMember, TmdbMovie, TmdbSearchResult


class FakeTmdbClient:
    def __init__(self):
        self.calls: list[dict] = []

    def search_movies(self, query: str, page: int = 1, include_adult: bool = False, language: str = "en-US") -> TmdbSearchResult:
        self.calls.append(
            {
                "query": query,
                "page": page,
                "include_adult": include_adult,
                "language": language,
            }
        )
        return TmdbSearchResult(
            page=page,
            total_pages=12,
            total_results=240,
            items=[
                TmdbMovie(
                    id=550,
                    title="Fight Club",
                    overview="An insomniac office worker...",
                    genre_ids=[18, 53],
                    genres=["Drama", "Thriller"],
                    backdrop_path="/pB8BM7pdSp6B6Ih7QZ4DrQ3PmJK.jpg",
                    release_date="1999-10-15",
                    runtime_minutes=None,
                    vote_average=8.4,
                    vote_count=29000,
                    popularity=84.2,
                    adult=False,
                    original_language="en",
                )
            ],
        )

    def get_movie(self, movie_id: str, language: str = "en-US") -> TmdbMovie:
        self.calls.append(
            {
                "movie_id": movie_id,
                "language": language,
            }
        )
        return TmdbMovie(
            id=550,
            title="Fight Club",
            overview="An insomniac office worker...",
            genre_ids=[18, 53],
            genres=["Drama", "Thriller"],
            backdrop_path="/pB8BM7pdSp6B6Ih7QZ4DrQ3PmJK.jpg",
            release_date="1999-10-15",
            runtime_minutes=139,
            vote_average=8.4,
            vote_count=29000,
            popularity=84.2,
            adult=False,
            original_language="en",
            director="David Fincher",
            cast=[
                TmdbCastMember(
                    id=819,
                    name="Edward Norton",
                    character="The Narrator",
                    profile_path="/profile1.jpg",
                    order=0,
                ),
                TmdbCastMember(
                    id=287,
                    name="Brad Pitt",
                    character="Tyler Durden",
                    profile_path="/profile2.jpg",
                    order=1,
                ),
            ],
        )


def test_search_movies_maps_payload_and_response() -> None:
    tmdb = FakeTmdbClient()
    service = SearchService(tmdb_client=tmdb)

    result = service.search_movies(
        SearchMovieQuery(
            q="  fight club  ",
            page=2,
            includeAdult=False,
            language="en-US",
        )
    )

    assert tmdb.calls == [
        {
            "query": "fight club",
            "page": 2,
            "include_adult": False,
            "language": "en-US",
        }
    ]
    assert result.provider == "tmdb"
    assert result.page == 2
    assert result.totalPages == 12
    assert result.totalResults == 240
    assert len(result.items) == 1
    assert result.items[0].movieId == "550"
    assert result.items[0].title == "Fight Club"
    assert result.items[0].genreIds == [18, 53]
    assert result.items[0].genres == ["Drama", "Thriller"]
    assert result.items[0].releaseDate == "1999-10-15"
    assert result.items[0].runtimeMinutes is None


def test_get_movie_maps_director_and_main_cast() -> None:
    tmdb = FakeTmdbClient()
    service = SearchService(tmdb_client=tmdb)

    result = service.get_movie(movie_id="550", language="en-US")

    assert tmdb.calls == [
        {
            "movie_id": "550",
            "language": "en-US",
        }
    ]
    assert result.movieId == "550"
    assert result.director == "David Fincher"
    assert len(result.cast) == 2
    assert result.cast[0].personId == "819"
    assert result.cast[0].name == "Edward Norton"
    assert result.cast[0].character == "The Narrator"
    assert result.cast[0].profilePath == "/profile1.jpg"
    assert result.cast[0].order == 0
