import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from tmdb_client import tmdb_get


def get_latest_movie_ids_file() -> Path:
    control_dir = Path("data/local_output/_control")
    files = list(control_dir.glob("extraction_date=*/movie_ids.csv"))

    if not files:
        raise FileNotFoundError(
            "Nenhum arquivo movie_ids.csv encontrado. "
            "Execute primeiro: python scripts/extract_discover_movies.py --target-movies 40"
        )

    return max(files, key=lambda file: file.stat().st_mtime)


def load_movie_ids(movie_ids_file: Path, limit: int | None = None) -> list[int]:
    df = pd.read_csv(movie_ids_file)

    if "movie_id_tmdb" not in df.columns:
        raise ValueError("A coluna movie_id_tmdb não foi encontrada no movie_ids.csv")

    movie_ids = df["movie_id_tmdb"].dropna().astype(int).drop_duplicates().tolist()

    if limit:
        movie_ids = movie_ids[:limit]

    return movie_ids


def build_review_record(
    movie_id: int,
    review: dict,
    page: int,
    api_total_pages: int,
    api_total_results: int,
    extraction_date: str,
    extraction_datetime: str,
) -> dict:
    author_details = review.get("author_details") or {}

    return {
        "review_id": review.get("id"),
        "movie_id_tmdb": movie_id,

        "author": review.get("author"),
        "author_name": author_details.get("name"),
        "author_username": author_details.get("username"),
        "author_avatar_path": author_details.get("avatar_path"),
        "author_rating": author_details.get("rating"),

        "content": review.get("content"),
        "created_at": review.get("created_at"),
        "updated_at": review.get("updated_at"),
        "url": review.get("url"),

        "source_page": page,
        "api_total_pages": api_total_pages,
        "api_total_results": api_total_results,

        "extraction_date": extraction_date,
        "etl_extraction_datetime": extraction_datetime,

        "raw_payload": json.dumps(review, ensure_ascii=False),
    }


def save_batch_to_parquet(records: list[dict], output_path: Path) -> None:
    df = pd.DataFrame(records)
    df.to_parquet(output_path, index=False)


def extract_movie_reviews(
    movie_ids_file: Path | None = None,
    limit: int | None = None,
    max_review_pages: int = 1,
    batch_size: int = 500,
) -> None:
    print(">>> Iniciando script extract_movie_reviews.py")

    extraction_datetime = datetime.now(timezone.utc).isoformat()
    extraction_date = datetime.now(timezone.utc).date().isoformat()

    if movie_ids_file is None:
        movie_ids_file = get_latest_movie_ids_file()

    movie_ids = load_movie_ids(movie_ids_file, limit=limit)

    output_dir = Path("data/local_output/movie_reviews") / f"extraction_date={extraction_date}"
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"Arquivo de movie_ids: {movie_ids_file}")
    print(f"Total de movie_ids para processar: {len(movie_ids)}")
    print(f"Máximo de páginas de reviews por filme: {max_review_pages}")
    print(f"Tamanho do lote: {batch_size}")
    print(f"Pasta de saída: {output_dir}")

    batch_records = []
    errors = []
    batch_number = 1
    total_reviews = 0
    total_movies_with_reviews = 0

    for index, movie_id in enumerate(movie_ids, start=1):
        try:
            first_response = tmdb_get(
                f"/movie/{movie_id}/reviews",
                params={"page": 1},
            )

            api_total_pages = first_response.get("total_pages", 0) or 0
            api_total_results = first_response.get("total_results", 0) or 0

            pages_to_collect = min(api_total_pages, max_review_pages)

            print(
                f"[{index}/{len(movie_ids)}] Filme {movie_id}: "
                f"{api_total_results} reviews encontradas, "
                f"coletando {pages_to_collect} página(s)"
            )

            if api_total_results > 0:
                total_movies_with_reviews += 1

            for page in range(1, pages_to_collect + 1):
                if page == 1:
                    response = first_response
                else:
                    response = tmdb_get(
                        f"/movie/{movie_id}/reviews",
                        params={"page": page},
                    )

                reviews = response.get("results", [])

                for review in reviews:
                    record = build_review_record(
                        movie_id=movie_id,
                        review=review,
                        page=page,
                        api_total_pages=api_total_pages,
                        api_total_results=api_total_results,
                        extraction_date=extraction_date,
                        extraction_datetime=extraction_datetime,
                    )

                    batch_records.append(record)
                    total_reviews += 1

                if len(batch_records) >= batch_size:
                    output_path = output_dir / f"movie_reviews_batch_{batch_number:03d}.parquet"
                    save_batch_to_parquet(batch_records, output_path)

                    print(f"Lote {batch_number:03d} salvo em: {output_path}")

                    batch_records = []
                    batch_number += 1

        except Exception as error:
            print(f"[{index}/{len(movie_ids)}] Erro ao coletar reviews do filme {movie_id}: {error}")

            errors.append(
                {
                    "movie_id_tmdb": movie_id,
                    "error_message": str(error),
                    "extraction_date": extraction_date,
                    "etl_extraction_datetime": extraction_datetime,
                }
            )

    if batch_records:
        output_path = output_dir / f"movie_reviews_batch_{batch_number:03d}.parquet"
        save_batch_to_parquet(batch_records, output_path)

        print(f"Lote {batch_number:03d} salvo em: {output_path}")

    if errors:
        errors_path = output_dir / "movie_reviews_errors.csv"
        pd.DataFrame(errors).to_csv(errors_path, index=False)
        print(f"Arquivo de erros salvo em: {errors_path}")

    print("")
    print("Extração de reviews finalizada.")
    print(f"Total de filmes processados: {len(movie_ids)}")
    print(f"Total de filmes com reviews: {total_movies_with_reviews}")
    print(f"Total de reviews coletadas: {total_reviews}")
    print(f"Total de erros: {len(errors)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--movie-ids-file",
        type=str,
        default=None,
        help="Caminho opcional para o arquivo movie_ids.csv",
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limite opcional de filmes para teste",
    )

    parser.add_argument(
        "--max-review-pages",
        type=int,
        default=1,
        help="Quantidade máxima de páginas de reviews por filme",
    )

    parser.add_argument(
        "--batch-size",
        type=int,
        default=500,
        help="Quantidade de reviews por arquivo Parquet",
    )

    args = parser.parse_args()

    movie_ids_file = Path(args.movie_ids_file) if args.movie_ids_file else None

    extract_movie_reviews(
        movie_ids_file=movie_ids_file,
        limit=args.limit,
        max_review_pages=args.max_review_pages,
        batch_size=args.batch_size,
    )