from __future__ import annotations

import csv
from pathlib import Path
from urllib.request import urlretrieve
from zipfile import ZipFile


MOVIELENS_LARGE_URL = "https://files.grouplens.org/datasets/movielens/ml-latest.zip"
TARGET_SIZE = 100

# Esquema base de asignacion genero -> emocion (Ekman + neutral).
EMOTION_GENRE_MAP = {
    "alegria": {"Comedy", "Animation", "Children", "Adventure", "Musical"},
    "tristeza": {"Drama", "Romance", "Musical"},
    "ira": {"Thriller", "Action", "Crime"},
    "miedo": {"Fantasy", "Animation", "Comedy"},
    "asco": {"Documentary", "Comedy"},
    "sorpresa": {"Mystery", "Sci-Fi", "Fantasy", "Thriller"},
    "neutral": {"Drama", "Documentary", "Action"},
}

# En empates, priorizamos emociones especificas sobre neutral.
EMOTION_PRIORITY = ["alegria", "tristeza", "ira", "miedo", "asco", "sorpresa", "neutral"]


def download_movielens_large(base_dir: Path) -> Path:
    zip_path = base_dir / "ml-latest.zip"
    extracted_dir = base_dir / "ml-latest"

    if extracted_dir.exists():
        print(f"El dataset ya existe en: {extracted_dir}")
        return extracted_dir

    print("Descargando MovieLens (ml-latest)...")
    urlretrieve(MOVIELENS_LARGE_URL, zip_path)

    print(f"Extrayendo en: {base_dir}")
    with ZipFile(zip_path, "r") as zip_file:
        zip_file.extractall(base_dir)

    zip_path.unlink(missing_ok=True)
    print(f"Descarga completa. Dataset disponible en: {extracted_dir}")
    return extracted_dir


def infer_emotions_from_genres(genres: str) -> str:
    tokens = set((genres or "").split("|"))
    scores = {emotion: 0 for emotion in EMOTION_GENRE_MAP}

    for emotion, mapped_genres in EMOTION_GENRE_MAP.items():
        scores[emotion] = len(tokens.intersection(mapped_genres))

    priority_idx = {emotion: idx for idx, emotion in enumerate(EMOTION_PRIORITY)}
    ordered = sorted(scores.items(), key=lambda x: (-x[1], priority_idx.get(x[0], 999)))
    selected = [name for name, score in ordered if score > 0][:2]
    if not selected:
        return "neutral"
    return "|".join(selected)


def build_emotion_dataset(base_dir: Path, target_size: int = TARGET_SIZE) -> Path:
    movielens_dir = base_dir / "ml-latest"
    movies_path = movielens_dir / "movies.csv"
    ratings_path = movielens_dir / "ratings.csv"
    seed_path = base_dir / "procesado" / "peliculas_conocidas.csv"

    if not movies_path.exists() or not ratings_path.exists():
        raise FileNotFoundError("No se encontraron movies.csv o ratings.csv en data/ml-latest")

    movies_by_id: dict[int, dict[str, str]] = {}
    with open(movies_path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            movie_id = int(row["movieId"])
            movies_by_id[movie_id] = {
                "movieId": str(movie_id),
                "title": row.get("title", ""),
                "genres": row.get("genres", ""),
            }

    rating_acc: dict[int, tuple[int, float]] = {}
    with open(ratings_path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            movie_id = int(row["movieId"])
            rating_val = float(row["rating"])
            count, total = rating_acc.get(movie_id, (0, 0.0))
            rating_acc[movie_id] = (count + 1, total + rating_val)

    ranked: list[dict[str, str | int | float]] = []
    for movie_id, movie in movies_by_id.items():
        count, total = rating_acc.get(movie_id, (0, 0.0))
        mean = (total / count) if count else 0.0
        ranked.append(
            {
                "movieId": movie_id,
                "title": movie["title"],
                "genres": movie["genres"],
                "rating_count": count,
                "rating_mean": round(mean, 3),
            }
        )

    ranked.sort(key=lambda x: (x["rating_count"], x["rating_mean"]), reverse=True)

    seed_ids: list[int] = []
    if seed_path.exists():
        with open(seed_path, "r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                raw_id = row.get("movieId", "").strip()
                if raw_id.isdigit():
                    seed_ids.append(int(raw_id))

    seed_set = set(seed_ids)
    seed_rows = [r for r in ranked if r["movieId"] in seed_set]
    remaining_rows = [r for r in ranked if r["movieId"] not in seed_set]

    selected: list[dict[str, str | int | float]] = []
    seen: set[int] = set()
    for row in seed_rows + remaining_rows:
        movie_id = int(row["movieId"])
        if movie_id in seen:
            continue
        seen.add(movie_id)
        selected.append(row)
        if len(selected) >= target_size:
            break

    for row in selected:
        row["estados_emocionales"] = infer_emotions_from_genres(str(row["genres"]))

    out_path = base_dir / "procesado" / "peliculas_100_emociones.csv"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with open(out_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "movieId",
                "title",
                "genres",
                "rating_count",
                "rating_mean",
                "estados_emocionales",
            ],
        )
        writer.writeheader()
        for row in selected:
            writer.writerow(
                {
                    "movieId": row["movieId"],
                    "title": row["title"],
                    "genres": row["genres"],
                    "rating_count": row["rating_count"],
                    "rating_mean": row["rating_mean"],
                    "estados_emocionales": row["estados_emocionales"],
                }
            )

    print(f"Dataset generado en: {out_path}")
    print(f"Peliculas guardadas: {len(selected)}")
    return out_path


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    download_movielens_large(base_dir)
    build_emotion_dataset(base_dir, target_size=TARGET_SIZE)


if __name__ == "__main__":
    main()
