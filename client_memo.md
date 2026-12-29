# Memo to Rafiq

**From:** Yaw Asiamah  
**Date:** 26 December 2026  
**Subject:** Your three morning numbers are ready

## What I found

1. **Consolidator A writes dates in two ways.** 03/04 can be 3 April or 4 March. Read the usual way, 2,461 rows land in the wrong month.
   Now a date is used only if one reading fits.
2. **Neither the airline nor the consolidator makes a fare dearer.** The dearest airline is 4.3 percent above the cheapest, and chance alone would do that.
   B's average is 16 percent higher only because it sells more flights abroad. Please do not change a price, or drop B, for either.
3. **People pay for the day they fly.** Fares are 77 to 78 percent higher on the Eid holidays and 68 percent in the winter holidays. I saw each only once,
   so it is a first sign and not a rule.

## What I built

One page with your three numbers, ready every morning. Today it holds 63,677 bookings, average fare 54,757 taka.

| What you asked for | Status | Evidence |
|---|---|---|
| Your three numbers every morning, without a spreadsheet | Done | One page joins both consolidators and shows each one apart |
| Someone can show why a number is what it is | Done | Your analyst can follow any booking back to its file and line |
| You hear about a bad file from us, not from a customer | Done, in practice runs | Three bad nights. Each time a message came, and no bad file reached your numbers |
| The same files always give the same numbers | Done | I ran three nights a second time and nothing moved |

## What I recommend

- **Tell me which days you plan with** for Eid and winter. I used the public holidays.
- **Tell me if you count differently.** 95 refunds and 150 dollar bookings stay out of the average. You called each row a booking, but 350 bookings
  came twice and I count them once. Your 10 busiest routes stay the same.
- **Tell me who may open the page.** Today only the computer that runs it can. I first add a login.
- **Ask both consolidators** if a fare is for one passenger or for the booking, as I report it.
- **Plan one rebuild.** Ten times the bookings works, and hourly files too. Both together need a rebuild first.

## What I could not stand behind

- **The travel month of 2,139 bookings.** They are in your fares and routes, not in the seasons.
- **Foreign airlines inside Bangladesh.** 19,466 of 25,988 bookings there. I do not know why.
