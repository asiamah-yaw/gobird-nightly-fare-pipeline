-- Every value we could not use, with the raw row it came from and the figure it is left out of.
-- The booking itself stays in fct_bookings, unless its reference is unusable.
{% set faults = [
    ('booking reference is not usable', 'booking_ref', 'every figure', 'not (' ~ usable_reference() ~ ')'),
    ('booking date can be read two ways', 'booking_date_text', 'seasons', "booking_date_status = 'AMBIGUOUS'"),
    ('booking date is blank or impossible', 'booking_date_text', 'seasons', "booking_date_status = 'MISSING'"),
    ('departure date can be read two ways', 'departure_date_text', 'seasons', "departure_date_status = 'AMBIGUOUS'"),
    ('departure date is blank or impossible', 'departure_date_text', 'seasons', "departure_date_status = 'MISSING'"),
    ('no usable origin', 'origin_text', 'routes', 'origin_city is null'),
    ('no usable destination', 'destination_text', 'routes', 'destination_city is null'),
    ('no usable fare', 'base_fare_text', 'average fare', 'total_fare_sent is null and coalesce(base_fare, 0) <= 0'),
    ('currency is missing or not known', 'currency_text', 'average fare', "coalesce(currency, '') not in ('BDT', 'USD')"),
    ('total does not match its parts', 'total_fare_text', 'nothing',
        'base_fare > 0 and abs(total_fare_sent - base_fare - taxes - fees) > 2'),
    ('return date is before the departure', 'return_date_text', 'nothing', 'return_date_clear < departure_date'),
    ('number of passengers is blank or zero', 'passengers_text', 'nothing', 'passengers is null'),
] %}

{% for reason, column, left_out_of, condition in faults %}
select
    landing_id, source_file, line_number, source_system, booking_ref,
    '{{ reason }}' as reason,
    {{ column }} as value_sent,
    '{{ left_out_of }}' as left_out_of
from {{ ref('int_bookings_dated') }}
where {{ condition }}
{% if not loop.last %}union all{% endif %}
{% endfor %}
