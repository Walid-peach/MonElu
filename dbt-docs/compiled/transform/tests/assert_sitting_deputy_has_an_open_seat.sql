select d.deputy_id, d.full_name, d.mandate_start
from "postgres"."public"."deputy_seat_status" s
join "postgres"."public"."deputies" d using (deputy_id)
where s.seat_status = 'sitting'
  and not exists (
      select 1
      from "postgres"."public"."deputy_mandates" m
      where m.deputy_id = d.deputy_id
        and m.ended_on is null
  )