import csv
from pathlib import Path


def cargar_dataset_movies() -> tuple[list[dict], float]:
    """
    Carga el dataset de MovieLens desde CSVs.

    Returns:
        tuple: (movies_df, media_rating_global)
            - movies_df: lista de diccionarios con estructura
              {movieId, title, genres, imdb_id, rating_mean, rating_count}
            - media_rating_global: promedio global de ratings
    """
    base_path = Path(__file__).parent.parent.parent / "data" / "ml-latest-small"

    movies_path = base_path / "movies.csv"
    ratings_path = base_path / "ratings.csv"
    links_path = base_path / "links.csv"

    movies = {}
    with open(movies_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            movies[row["movieId"]] = {
                "movieId": row["movieId"],
                "title": row["title"],
                "genres": row["genres"],
            }

    imdb_ids = {}
    with open(links_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            imdb_ids[row["movieId"]] = row["imdbId"]

    ratings_by_movie = {}
    all_ratings = []
    with open(ratings_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            movie_id = row["movieId"]
            rating = float(row["rating"])
            all_ratings.append(rating)

            if movie_id not in ratings_by_movie:
                ratings_by_movie[movie_id] = []
            ratings_by_movie[movie_id].append(rating)

    for movie_id, movie in movies.items():
        ratings = ratings_by_movie.get(movie_id, [])
        movie["rating_count"] = len(ratings)
        movie["rating_mean"] = sum(ratings) / len(ratings) if ratings else 0.0
        movie["imdb_id"] = imdb_ids.get(movie_id, "")

    movies_df = list(movies.values())
    media_global = sum(all_ratings) / len(all_ratings) if all_ratings else 0.0

    return movies_df, media_global
