create or replace external table `tmdb-data-pipeline-497717.bronze.movies`
options (
  format = 'PARQUET',
  uris = ['gs://tmdb-bronze-movies/movies/extraction_date=*/discover_movie_page_*.parquet']
);

create or replace external table `tmdb-data-pipeline-497717.bronze.movie_details`
options (
  format = 'PARQUET',
  uris = ['gs://tmdb-bronze-movies/movie_details/extraction_date=*/movie_details_batch_*.parquet']
);

create or replace external table `tmdb-data-pipeline-497717.movie_reviews`
options (
  format = 'PARQUET',
  uris = ['gs://tmdb-bronze-movies/movie_reviews/extraction_date=*/movie_reviews_batch_*.parquet']
);

create or replace external table `tmdb-data-pipeline-497717.bronze.genres`
options (
  format = 'PARQUET',
  uris = ['gs://tmdb-bronze-movies/genres/extraction_date=*/movie_genres.parquet']
);