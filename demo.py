"""Next runs, fire counts, and the day-of-month/day-of-week surprise."""
import time
from datetime import datetime, timedelta

from cronparse import CronExpression

start = datetime(2026, 1, 1, 0, 0)
print(f"start: {start} (a {start.strftime('%A')})")
print()
for expr in ["*/15 9-17 * * mon-fri", "0 3 * * *", "0 0 1 */3 *", "30 4 13 * 5"]:
    runs = CronExpression(expr).next_runs(5, start)
    shown = ", ".join(r.strftime("%Y-%m-%d %H:%M (%a)") for r in runs)
    print(f"{expr:<24} -> {shown}")

print()
print("== why '30 4 13 * 5' is not only the 13th")
c = CronExpression("30 4 13 * 5")
for r in c.next_runs(6, start):
    print(f"  {r:%Y-%m-%d %H:%M} is a {r:%A}, day of month {r.day}")

print()
print("== fires in 2026")
year_start, year_end = datetime(2026, 1, 1), datetime(2027, 1, 1)
for expr in ["* * * * *", "*/15 9-17 * * mon-fri", "0 0 * * 0", "0 0 29 2 *"]:
    c = CronExpression(expr)
    cursor = year_start
    count = 0
    while True:
        nxt = c.next_run(cursor, max_years=2)
        if nxt is None or nxt >= year_end:
            break
        count += 1
        cursor = nxt
    print(f"  {expr:<24}{count:>7}")

print()
print("== match throughput")
c = CronExpression("*/5 8-18 * * mon-fri")
samples = [datetime(2026, 3, 2, 0, 0) + timedelta(minutes=i) for i in range(20000)]
t0 = time.perf_counter()
matched = sum(1 for s in samples if c.matches(s))
ms = (time.perf_counter() - t0) * 1000
print(f"  {len(samples)} timestamps checked in {ms:.1f} ms ({ms / len(samples) * 1000:.2f} us each), {matched} matched")
