-- Every raw row is a booking, a counted copy of one, in quarantine because its reference is unusable, or in a file
-- that a person took out or a newer version replaced.
with counts as (
    select
        (select count(*) from {{ source('raw', 'consolidator_a') }})
            + (select count(*) from {{ source('raw', 'consolidator_b') }}) as raw_rows,
        (select coalesce(sum(rows_received), 0) from {{ ref('fct_bookings') }}) as booking_rows,
        (select count(*) from {{ ref('quarantine') }} where left_out_of = 'every figure') as unusable_rows,
        (select coalesce(sum(row_count), 0) from {{ source('raw', 'landing_log') }}
         join {{ ref('files_left_out') }} using (landing_id)) as left_out_rows
)
select * from counts where raw_rows <> booking_rows + unusable_rows + left_out_rows
