select d.deputy_id, d.full_name, d.mandate_start
from {{ source('raw', 'deputy_seat_status') }} s
join {{ source('raw', 'deputies') }} d using (deputy_id)
where s.seat_status = 'sitting'
  and not exists (
      select 1
      from {{ source('raw', 'deputy_mandates') }} m
      where m.deputy_id = d.deputy_id
        and m.ended_on is null
  )
