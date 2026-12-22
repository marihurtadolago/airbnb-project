"""Reproduce the budget from the measured snapshot and Azure price observations."""

from math import ceil

ROWS = 9986631
# One Hot LRS copy of raw, curated and warehouse, including the snapshot history in scope.
GIB = (206361933 + 71926912 + 518795264) / 2**30
for scale, workers in [(1, 1), (10, 1), (100, 2), (1000, 8), (10000, 64)]:
    # D4as v5 equivalents. Two full batch passes per month, 5 minutes worker startup
    # per pass, one 15 min coordinator window daily. No continuously running database.
    gib = GIB * scale
    hours = 30 * 0.25 + 2 * (workers * 5 / 60 + 10 * scale / 3600 / 0.65)
    writes = 120 + 2 * ceil(gib * 1024 / 4)
    reads = 300 + 4 * ceil(gib * 1024 / 4)
    storage = gib * 0.0196
    operations = (writes * 0.054 + reads * 0.0043) / 10000
    compute = hours * 0.208
    total = storage + operations + compute
    print(
        f"| {scale:,} | {ROWS*scale:,} | {gib:,.2f} | {workers} | {hours:.2f} | "
        f"{storage:.2f} | {operations:.3f} | {compute:.2f} | {total:.2f} | {total*12:.2f} |"
    )
