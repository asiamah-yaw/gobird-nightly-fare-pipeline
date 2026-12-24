-- Every booking is in each of Rafiq's three tables exactly once, or counted there as left out.
with bookings as (select count(*) as n from {{ ref('fct_bookings') }}),
totals as (
    select 'average_fare_by_airline' as table_name,
           sum(bookings + refunds_left_out + other_currency_left_out + no_fare_left_out) as n
    from {{ ref('average_fare_by_airline') }}
    union all select 'popular_routes', sum(bookings) from {{ ref('popular_routes') }}
    union all select 'fares_by_season', sum(bookings + left_out_of_average) from {{ ref('fares_by_season') }}
    union all select 'fares_by_season, by booking date', sum(bookings_by_booking_date + left_out_by_booking_date) from {{ ref('fares_by_season') }}
)
select t.* from totals as t, bookings as b where t.n is distinct from b.n
