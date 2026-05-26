import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from tmdb_client import tmdb_get


def get_latest_movie_ids_file() -> Path:
    """
    Busca automaticamente o arquivo movie_ids.csv mais recente gerado pelo /discover/movie.
    """

    control_dir = Path("data/local_output/_control")

    files = list(control_dir.glob("extraction_date=*/movie_ids.csv"))

    if not files:
        raise FileNotFoundError(
            "Nenhum arquivo movie_ids.csv encontrado. "
            "Execute primeiro o script extract_discover_movies.py"
        )

    latest_file = max(files, key=lambda file: file.stat().st_mtime)

    return latest_file


def load_movie_ids(movie_ids_file: Path, limit: int | None = None) -> list[int]:
    """
    Lê os movie_ids do arquivo CSV.
    """

    df = pd.read_csv(movie_ids_file)

    if "movie_id_tmdb" not in df.columns:
        raise ValueError("A coluna movie_id_tmdb não foi encontrada no arquivo movie_ids.csv")

    movie_ids = df["movie_id_tmdb"].dropna().astype(int).drop_duplicates().tolist()

    if limit:
        movie_ids = movie_ids[:limit]

    return movie_ids


def build_movie_detail_record(
    movie: dict,
    extraction_date: str,
    extraction_datetime: str,
) -> dict:
    """
    Padroniza o payload retornado pelo endpoint /movie/{movie_id}.
    Mantém campos principais e arrays importantes para UNNEST no BigQuery.
    """

    return {
        "movie_id_tmdb": movie.get("id"),
        "imdb_id": movie.get("imdb_id"),
        "title": movie.get("title"),
        "original_title": movie.get("original_title"),
        "original_language": movie.get("original_language"),
        "overview": movie.get("overview"),
        "poster_path": movie.get("poster_path"),
        "backdrop_path": movie.get("backdrop_path"),
        "homepage": movie.get("homepage"),
        "tagline": movie.get("tagline"),
        "status": movie.get("status"),
        "release_date": movie.get("release_date"),
        "runtime": movie.get("runtime"),
        "budget": movie.get("budget"),
        "revenue": movie.get("revenue"),
        "popularity": movie.get("popularity"),
        "vote_average": movie.get("vote_average"),
        "vote_count": movie.get("vote_count"),
        "adult": movie.get("adult"),
        "video": movie.get("video"),

        # Arrays/estruturas que depois serão explodidos com UNNEST no BigQuery/dbt
        "genres": movie.get("genres", []),
        "production_companies": movie.get("production_companies", []),
        "production_countries": movie.get("production_countries", []),
        "spoken_languages": movie.get("spoken_languages", []),

        # Campos técnicos
        "extraction_date": extraction_date,
        "etl_extraction_datetime": extraction_datetime,

        # Payload completo para auditoria
        "raw_payload": json.dumps(movie, ensure_ascii=False),
    }


def save_batch_to_parquet(records: list[dict], output_path: Path) -> None:
    """
    Salva o lote em Parquet preservando arrays e structs quando possível.
    """

    table = pa.Table.from_pylist(records)
    pq.write_table(table, output_path)


def save_errors(errors: list[dict], extraction_date: str) -> Path | None:
    """
    Salva eventuais erros em CSV para auditoria.
    """

    if not errors:
        return None

    output_dir = Path("data/local_output/_control") / f"extraction_date={extraction_date}"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / "movie_details_errors.csv"

    df = pd.DataFrame(errors)
    df.to_csv(output_path, index=False)

    return output_path


def extract_movie_details(
    movie_ids_file: Path | None = None,
    limit: int | None = None,
    batch_size: int = 100,
) -> None:
    extraction_datetime = datetime.now(timezone.utc).isoformat()
    extraction_date = datetime.now(timezone.utc).date().isoformat()

    if movie_ids_file is None:
        movie_ids_file = get_latest_movie_ids_file()

    movie_ids = load_movie_ids(movie_ids_file, limit=limit)

    output_dir = Path("data/local_output/movie_details") / f"extraction_date={extraction_date}"
    output_dir.mkdir(parents=True, exist_ok=True)

    print("Iniciando extração de detalhes dos filmes")
    print(f"Arquivo de movie_ids: {movie_ids_file}")
    print(f"Total de movie_ids para processar: {len(movie_ids)}")
    print(f"Tamanho do lote: {batch_size}")
    print(f"Pasta de saída: {output_dir}")

    batch_records = []
    errors = []
    batch_number = 1
    total_success = 0

    for index, movie_id in enumerate(movie_ids, start=1):
        try:
            movie = tmdb_get(f"/movie/{movie_id}")

            record = build_movie_detail_record(
                movie=movie,
                extraction_date=extraction_date,
                extraction_datetime=extraction_datetime,
            )

            batch_records.append(record)
            total_success += 1

            print(f"[{index}/{len(movie_ids)}] Filme {movie_id} coletado")

        except Exception as error:
            print(f"[{index}/{len(movie_ids)}] Erro ao coletar filme {movie_id}: {error}")

            errors.append(
                {
                    "movie_id_tmdb": movie_id,
                    "error_message": str(error),
                    "extraction_date": extraction_date,
                    "etl_extraction_datetime": extraction_datetime,
                }
            )

        if len(batch_records) >= batch_size:
            output_path = output_dir / f"movie_details_batch_{batch_number:03d}.parquet"
            save_batch_to_parquet(batch_records, output_path)

            print(f"Lote {batch_number:03d} salvo com {len(batch_records)} registros em {output_path}")

            batch_records = []
            batch_number += 1

    if batch_records:
        output_path = output_dir / f"movie_details_batch_{batch_number:03d}.parquet"
        save_batch_to_parquet(batch_records, output_path)

        print(f"Lote {batch_number:03d} salvo com {len(batch_records)} registros em {output_path}")

    errors_path = save_errors(errors, extraction_date)

    print("")
    print("Extração de detalhes finalizada.")
    print(f"Total de sucessos: {total_success}")
    print(f"Total de erros: {len(errors)}")

    if errors_path:
        print(f"Arquivo de erros: {errors_path}")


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
        "--batch-size",
        type=int,
        default=100,
        help="Quantidade de filmes por arquivo Parquet",
    )

    args = parser.parse_args()

    movie_ids_file = Path(args.movie_ids_file) if args.movie_ids_file else None

    extract_movie_details(
        movie_ids_file=movie_ids_file,
        limit=args.limit,
        batch_size=args.batch_size,
    )