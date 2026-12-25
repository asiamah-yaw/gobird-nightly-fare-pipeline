# Memo to Rafiq

> **Draft, to be reviewed by Yaw.**

**From:** Yaw Asiamah  
**Date:** 25 December 2026  
**Subject:** Your three morning numbers are ready

## What I found

1. **Consolidator A mixes two ways of writing dates.** 03/04 can be 3 April or 4 March. Read the usual way, 2,461 rows land in the wrong month and nothing
   looks wrong. We now fill in a date only when one reading is possible.
2. **Consolidator B is not dearer.** Its average is 28 percent higher only because it sells more flights abroad. Please do not drop B for its price.
3. **People pay for the day they fly.** Fares are 77 to 78 percent higher on the Eid holidays and 68 percent higher in the winter holidays. That is one Eid
   of each kind and one winter, so it is a first sign and not a rule.

## What I built

One page with your three numbers, ready every morning. Today it holds 63,677 bookings with an average fare of 54,757 taka. For now it opens only on
the computer it runs on. Your team changes one setting to open it in the office.

| What you asked for | Status | Evidence |
|---|---|---|
| Fare by airline, popular routes and fares by season every morning, without a spreadsheet | Done | The page joins both consolidators, and shows fares and routes for each one apart |
| Someone can show why a number is what it is | Done | Your analyst can follow any booking back to the file and line it came from |
| You hear about a bad file from us, not from a customer | Done, in practice runs | Three bad nights. Each time a message said what was wrong, and nothing from the bad files reached your numbers |
| The same files always give the same numbers | Done | I ran three nights a second time and nothing moved |

## What I recommend

- **Tell me which days you plan with** for Eid and winter. I used the public holidays.
- **Keep refunds and dollar bookings out of the average.** They are out now: 95 refunds and 150 dollar bookings. Tell me if you want it otherwise.
- **Ask both consolidators** whether a fare is for one passenger or for the whole booking.
- **Plan one rebuild.** Ten times the bookings took under 3 minutes in my test, and files every hour work too. If both come together, one part should be rebuilt
  first. I would do it when a night takes longer than 10 minutes.

## What I could not stand behind

- **Fare for each passenger.** I report the fare of a booking, because I cannot tell which one the files mean.
- **The travel month of 2,139 bookings.** They count in your fares and routes, but not in the seasons.
- **Foreign airlines inside Bangladesh.** 19,466 of the 25,988 bookings inside the country are on them. I do not know why.
