{{ config(materialized='table') }}

select distinct
    cast(language.element.iso_639_1 as string) as language_code,
    cast(language.element.english_name as string) as english_name,
    cast(language.element.name as string) as language_name
from {{ ref('silver_movie_details') }}
cross join unnest(spoken_languages.list) as language
where language.element.iso_639_1 is not null