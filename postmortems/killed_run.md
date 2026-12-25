# Post-mortem: the run that died halfway

> **Draft.** I will rewrite this in my own words before I hand it in.

Night of 10 September 2026. A drill I ran myself on 25 December 2026. Times are UTC. [Run and proof](../evidence/phase4/06_drill_killed_run.txt)

## In short

I killed the program that starts the steps while it was writing the bookings table. Rafiq's numbers stayed on the last good night, and the run finished by itself
after a restart. In my first try the pipeline recovered but told nobody, and that was the real fault.

## Timeline

| Time | What happened |
|---|---|
| 06:42:58 | The night starts. Both files are loaded. |
| 06:43:28 | The scheduler is killed while the bookings table is being written. |
| 06:43:29 | Rafiq's tables still show 65,079 bookings, the night before. |
| 06:45:22 | Email: the scheduler does not answer. |
| 06:45:54 | I start it again with `docker compose up -d`. |
| 06:46:07 | The step that was cut off runs again by itself. |
| 06:46:22 | Email: the scheduler is back. |
| 06:46:35 | The night is green. The figures are the same as if nothing had gone wrong. |

Then I killed only the step, not the scheduler. An email said "Interrupted, trying again", and the night was green after 85 seconds.

## What Rafiq would have seen

The numbers of the night before, complete, for 3 minutes. At 02:00 he would not have noticed. If nobody had started the scheduler again, he would have had old numbers in the
morning.

## Root cause

The scheduler sends the emails. When it is down it cannot say so. This was on my list of known limits, but I had not done anything about it.

## Why the pipeline did not catch it at first

In my [first try](../evidence/phase4/06_drill_killed_run_first_try.txt) no email came about the crash. The run turned green after the restart, so nobody would have known that
it happened. The data was safe because a table is replaced only when the new one is complete, and a file is never loaded twice.

## What changed

- **Done:** a watchdog in its own container asks the scheduler every 30 seconds whether it is there. After about two minutes of silence it sends an email.
- **Done:** a step that is cut off and starts again sends an email too.
- **Limit that stays:** if the whole computer or Docker is off, no email can come from it. Somebody at GoBird has to notice that, or a second computer has to watch.
