-- "What happened to that booking?" One fare sent as "BDT --" with no total, or the nearest to it.
\echo 'The booking we follow'
select booking_ref as ref from mart.quarantine where reason = 'no usable fare' and value_sent = 'BDT --' order by 1 limit 1 \gset
\echo :ref
\echo 'The raw row, as sent'
select ref, carrier, "from", "to", fare_amount, tax_amount, fee_amount, grand_total, _source_file, _line_number
from raw.consolidator_b where ref = :'ref' order by _line_number;
\echo 'Why the value could not be used'
select source_file, line_number, reason, value_sent, left_out_of from mart.quarantine where booking_ref = :'ref' order by 2;
\echo 'The booking as we count it'
select booking_ref, route, total_fare, fare_use, rows_received, line_number from mart.fct_bookings where booking_ref = :'ref';
\echo 'The one booking with no fare at all: still a booking, still in the routes, not in the average'
select booking_ref, route, total_fare, fare_use, rows_received, source_file, line_number from mart.fct_bookings where fare_use = 'no fare';
