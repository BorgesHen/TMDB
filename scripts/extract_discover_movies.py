import argparse
import json
import math
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from tmdb_client import tmdb_get


RESULTS_PER_PAGE = 20


DISCOVER_PARAMS = {
    "primary_release_date.gte": "2000-01-01",
    "vote_count.gte": 100,
    "include_adult": "false",
    "include_video": "false",
    "sort_by": "popularity.desc",
}


def build_movie_record(
    movie: dict,
    page: int,
    api_total_pages: int,
    api_total_results: int,
    extraction_date: str,
    extraction_datetime: str,
) -> dict:
    """
    Padroniza um filme retornado pelo /discover/movie.
    Mantém os principais campos e também o payload original como string JSON.
    """

    return {
        "movie_id_tmdb": movie.get("id"),
        "title": movie.get("title"),
        "original_title": movie.get("original_title"),
        "original_language": movie.get("original_language"),
        "overview": movie.get("overview"),
        "poster_path": movie.get("poster_path"),
        "backdrop_path": movie.get("backdrop_path"),
        "release_date": movie.get("release_date"),
        "popularity": movie.get("popularity"),
        "vote_average": movie.get("vote_average"),
        "vote_count": movie.get("vote_count"),
        "adult": movie.get("adult"),
        "video": movie.get("video"),
        "genre_ids": movie.get("genre_ids", []),
        "source_page": page,
        "api_total_pages": api_total_pages,
        "api_total_results": api_total_results,
        "extraction_date": extraction_date,
        "etl_extraction_datetime": extraction_datetime,
        "raw_payload": json.dumps(movie, ensure_ascii=False),
    }


def save_page_to_parquet(records: list[dict], output_path: Path) -> None:
    df = pd.DataFrame(records)
    df.to_parquet(output_path, index=False)


def save_movie_ids(movie_ids: list[int], extraction_date: str) -> Path:
    """
    Salva um arquivo auxiliar local com os movie_ids encontrados.
    Esse arquivo será útil para a próxima etapa: buscar /movie/{movie_id}.
    """

    output_dir = Path("data/local_output/_control") / f"extraction_date={extraction_date}"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / "movie_ids.csv"

    unique_movie_ids = list(dict.fromkeys(movie_ids))

    df = pd.DataFrame({"movie_id_tmdb": unique_movie_ids})
    df.to_csv(output_path, index=False)

    return output_path


def extract_discover_movies(target_movies: int = 1000) -> None:
    extraction_datetime = datetime.now(timezone.utc).isoformat()
    extraction_date = datetime.now(timezone.utc).date().isoformat()

    pages_to_collect = math.ceil(target_movies / RESULTS_PER_PAGE)

    output_dir = Path("data/local_output/movies") / f"extraction_date={extraction_date}"
    output_dir.mkdir(parents=True, exist_ok=True)

    all_movie_ids = []
    total_saved_records = 0

    print(f"Iniciando extração do /discover/movie")
    print(f"Meta de filmes: {target_movies}")
    print(f"Páginas previstas: {pages_to_collect}")
    print(f"Pasta de saída: {output_dir}")

    for page in range(1, pages_to_collect + 1):
        params = DISCOVER_PARAMS.copy()
        params["page"] = page

        response = tmdb_get("/discover/movie", params=params)

        results = response.get("results", [])
        api_total_pages = response.get("total_pages")
        api_total_results = response.get("total_results")

        if not results:
            print(f"Página {page} sem resultados. Encerrando extração.")
            break

        records = []

        for movie in results:
            movie_id = movie.get("id")

            if movie_id is not None:
                all_movie_ids.append(movie_id)

            records.append(
                build_movie_record(
                    movie=movie,
                    page=page,
                    api_total_pages=api_total_pages,
                    api_total_results=api_total_results,
                    extraction_date=extraction_date,
                    extraction_datetime=extraction_datetime,
                )
            )

        output_path = output_dir / f"discover_movie_page_{page:03d}.parquet"
        save_page_to_parquet(records, output_path)

        total_saved_records += len(records)

        print(
            f"Página {page:03d} salva com {len(records)} filmes "
            f"em {output_path}"
        )

        if total_saved_records >= target_movies:
            break

    movie_ids_path = save_movie_ids(all_movie_ids, extraction_date)

    print("")
    print("Extração finalizada.")
    print(f"Total de registros salvos: {total_saved_records}")
    print(f"Total de movie_ids únicos: {len(list(dict.fromkeys(all_movie_ids)))}")
    print(f"Arquivo auxiliar de movie_ids: {movie_ids_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--target-movies",
        type=int,
        default=1000,
        help="Quantidade aproximada de filmes a coletar no /discover/movie",
    )

    args = parser.parse_args()

    extract_discover_movies(target_movies=args.target_movies)