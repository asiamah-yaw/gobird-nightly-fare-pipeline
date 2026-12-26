# Memo to Rafiq

> **Draft, to be reviewed by Yaw.**

**From:** Yaw Asiamah  
**Date:** 26 December 2026  
**Subject:** Your three morning numbers are ready

## What I found

1. **Consolidator A mixes two ways of writing dates.** 03/04 can be 3 April or 4 March. Read the usual way, 2,461 rows land in the wrong month
   unnoticed. We now fill in a date only when one reading is possible.
2. **Neither the airline nor the consolidator makes a fare dearer.** The dearest airline is 4.4 percent above the cheapest, and chance alone would do that.
   B's average is 28 percent higher only because it sells more flights abroad. Please do not change a price, or drop B, for either.
3. **People pay for the day they fly.** Fares are 77 to 78 percent higher on the Eid holidays and 68 percent higher in the winter holidays. That is one Eid
   of each kind and one winter, so it is a first sign and not a rule.

## What I built

One page with your three numbers, ready every morning. Today it holds 63,677 bookings with an average fare of 54,757 taka. Your team changes
one setting to open it in the office.

| What you asked for | Status | Evidence |
|---|---|---|
| Your three numbers every morning, without a spreadsheet | Done | One page joins both consolidators and shows each one apart |
| Someone can show why a number is what it is | Done | Your analyst can follow any booking back to the file and line it came from |
| You hear about a bad file from us, not from a customer | Done, in practice runs | Three bad nights. Each time a message said what was wrong, and no bad file reached your numbers |
| The same files always give the same numbers | Done | I ran three nights a second time and nothing moved |

## What I recommend

- **Tell me which days you plan with** for Eid and winter. I used the public holidays.
- **Tell me if you count differently.** 95 refunds and 150 dollar bookings stay out of the average. You called each row a booking, but 350 bookings
  came twice and I count them once. Your 10 busiest routes are the same either way.
- **Ask both consolidators** whether a fare is for one passenger or for the whole booking.
- **Plan one rebuild.** Ten times the bookings took under 3 minutes in my test, and files every hour work too. If both come together, one part
  must be rebuilt first. I would do it when a night takes longer than 10 minutes.

## What I could not stand behind

- **Fare for each passenger.** I report the fare of a booking. The files do not say which one it is.
- **The travel month of 2,139 bookings.** They are in your fares and routes, not in the seasons.
- **Foreign airlines inside Bangladesh.** 19,466 of the 25,988 bookings inside the country are on them. I do not know why.
