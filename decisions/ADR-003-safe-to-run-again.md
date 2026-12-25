# ADR-003: Safe to run again

> **Draft.** I will rewrite this in my own words before I hand it in.

**Date:** 25 December 2026. **Status:** in use.

## The question

A night can be run twice, a file can be sent twice, and a run can die halfway. How do we never count a booking twice?

## What I chose

1. **By content.** Each file gets a fingerprint of its bytes. The same content is loaded once, whatever its name. The database itself refuses a second load.
2. **All or nothing.** The rows of a file and its line in the landing log are saved together. If the load breaks off, neither is there.
3. **A corrected file is a new version.** It is added beside the old one, and nothing is overwritten.
4. **One row for each booking.** The key is the consolidator and the booking number. The latest file wins, then the later arrival, then the fullest row,
   then the later line.
5. **A person can take a file out.** Its rows stay in raw, and no figure counts them.

## What I did not choose

- **Delete the day and load it again.** It is simple, but the undated files hold more than a year, and a correction would erase what was sent before.
- **Go by file name.** A corrected file has the same name, so it would be ignored.
- **Remove double rows only in the last table.** Raw would grow with every run, and nobody could tell a resent file from a new one.

## Proof

I ran three nights a second time. The fingerprints of the bookings and of all three figures stayed the same
([change request](../change_request.md)). After each of the three drills they were the same as in a database where nothing had gone wrong.

## What it costs

The rule "the fullest row wins" keeps an old value when a consolidator blanks it on purpose in the same file. I have not seen that happen.

## If I am wrong

If a consolidator ever uses a booking number again for another trip, the two would become one booking. The check that booking numbers follow the dates
warns for A. B's numbers are not in date order, so there I would not see it.
