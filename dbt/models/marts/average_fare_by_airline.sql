-- Average total fare for each booking, in taka. Refunds and other currencies are counted beside it.
-- It waits for the checks on the values we could not use: {{ ref('quarantine') }}
select
    f.airline_code,
    coalesce(a.airline_name, f.airline_code) as airline_name,
    {{ average_fares() }},
    count(*) filter (where fare_use = 'refund') as refunds_left_out,
    count(*) filter (where fare_use = 'other currency') as other_currency_left_out,
    count(*) filter (where fare_use = 'no fare') as no_fare_left_out
from {{ ref('fct_bookings') }} as f
left join {{ ref('airlines') }} as a using (airline_code)
group by f.airline_code, a.airline_name
