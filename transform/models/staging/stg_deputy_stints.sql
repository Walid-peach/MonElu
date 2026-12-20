select deputy_id, started_at, ended_at
from {{ source('raw', 'deputy_stints') }}
