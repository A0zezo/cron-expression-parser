# cron-expression-parser

A five-field cron parser with no dependencies: parse `*`, lists, ranges, steps and month or weekday
names, test a datetime, and find the next run. When both day-of-month and day-of-week are
restricted it follows POSIX and matches either one, which surprises people, so the demo prints the
dates that behaviour produces.

## Layout

```
cronparse/parser.py  CronExpression: field parsing, matching, next_run and next_runs
tests/test_parser.py 13 tests, including month rollover, leap day, Sunday as 0 or 7, and parse errors
demo.py              the runs whose output is below
```

## Run it

```
pip install -r requirements.txt
python demo.py
python -m pytest -q
```

## Real output

`python demo.py`:

```
start: 2026-01-01 00:00:00 (a Thursday)

*/15 9-17 * * mon-fri    -> 2026-01-01 09:00 (Thu), 2026-01-01 09:15 (Thu), 2026-01-01 09:30 (Thu), 2026-01-01 09:45 (Thu), 2026-01-01 10:00 (Thu)
0 3 * * *                -> 2026-01-01 03:00 (Thu), 2026-01-02 03:00 (Fri), 2026-01-03 03:00 (Sat), 2026-01-04 03:00 (Sun), 2026-01-05 03:00 (Mon)
0 0 1 */3 *              -> 2026-04-01 00:00 (Wed), 2026-07-01 00:00 (Wed), 2026-10-01 00:00 (Thu), 2027-01-01 00:00 (Fri), 2027-04-01 00:00 (Thu)
30 4 13 * 5              -> 2026-01-02 04:30 (Fri), 2026-01-09 04:30 (Fri), 2026-01-13 04:30 (Tue), 2026-01-16 04:30 (Fri), 2026-01-23 04:30 (Fri)

== why '30 4 13 * 5' is not only the 13th
  2026-01-02 04:30 is a Friday, day of month 2
  2026-01-09 04:30 is a Friday, day of month 9
  2026-01-13 04:30 is a Tuesday, day of month 13
  2026-01-16 04:30 is a Friday, day of month 16
  2026-01-23 04:30 is a Friday, day of month 23
  2026-01-30 04:30 is a Friday, day of month 30

== fires in 2026
  * * * * *                525599
  */15 9-17 * * mon-fri      9396
  0 0 * * 0                    52
  0 0 29 2 *                    0

== match throughput
  20000 timestamps checked in 2.2 ms (0.11 us each), 1320 matched
```

`python -m pytest -q`:

```
13 passed in 0.01s
```

## What the numbers say

- From 2026-01-01 00:00, `*/15 9-17 * * mon-fri` fires at 09:00, 09:15, 09:30 and so on, and
  `0 0 1 */3 *` jumps to April 1 because January 1 00:00 is the boundary the search starts after.
- `30 4 13 * 5` fires on every Friday as well as the 13th: the first six runs are Jan 2, 9, 13, 16,
  23 and 30, and only the third of those is a 13th. That is the POSIX either-or rule, not a bug.
- `* * * * *` has 525599 runs in 2026 rather than 525600, because `next_run` is strictly after the
  given time and the count starts one minute past midnight on January 1.
- `0 0 29 2 *` has no run in 2026, which the search reports as zero rather than as an error.
- Matching is cheap: 20000 timestamps checked in 2.2 ms, about 0.11 microseconds each.

## Limits

- Five fields only. No seconds, no `@daily`-style macros, no `?`, no `L`, `W` or `#` modifiers, no
  timezone handling: datetimes are naive and compared as given.
- `next_run` walks forward day by day and then hour by hour, so a schedule that never fires costs a
  full search up to `max_years` (default 4) before it returns None.
- Day-of-week accepts 0 to 7 with both 0 and 7 meaning Sunday, but names are English three-letter
  abbreviations only.
- The parser keeps no state and caches nothing, so repeated matching re-checks the same sets.
