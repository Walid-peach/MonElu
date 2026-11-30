
    
    

select
    mandate_uid as unique_field,
    count(*) as n_records

from "postgres"."public"."deputy_mandates"
where mandate_uid is not null
group by mandate_uid
having count(*) > 1


