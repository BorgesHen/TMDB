{{ config(materialized='view', alias='ft_movie_reviews') }}

select
    review_id as review_key,
    movie_id_tmdb as movie_key,
    author,
    author_name,
    author_username,
    author_avatar_path,
    author_rating,
    content,
    created_at,
    updated_at,
    url,
    source_page as page,
    api_total_pages as total_pages,
    api_total_results as total_results
from {{ ref('silver_movie_reviews') }}