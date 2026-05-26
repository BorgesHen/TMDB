from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from tmdb_client import tmdb_get


def extract_genres() -> list[dict]:
    response = tmdb_get("/genre/movie/list")

    extraction_datetime = datetime.now(timezone.utc).isoformat()
    extraction_date = datetime.now(timezone.utc).date().isoformat()

    genres = response.get("genres", [])

    records = []

    for genre in genres:
        records.append(
            {
                "genre_id_tmdb": genre.get("id"),
                "genre_name": genre.get("name"),
                "extraction_date": extraction_date,
                "etl_extraction_datetime": extraction_datetime,
            }
        )

    return records


def save_genres_to_parquet(records: list[dict]) -> Path:
    extraction_date = datetime.now(timezone.utc).date().isoformat()

    output_dir = Path("data/local_output/genres") / f"extraction_date={extraction_date}"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / "movie_genres.parquet"

    df = pd.DataFrame(records)
    df.to_parquet(output_path, index=False)

    return output_path


if __name__ == "__main__":
    genres = extract_genres()

    print(f"Total de gêneros coletados: {len(genres)}")

    output_path = save_genres_to_parquet(genres)

    print(f"Arquivo Parquet gerado em: {output_path}")

    for genre in genres[:5]:
        print(genre)