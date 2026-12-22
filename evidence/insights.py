"""Run python -m evidence.insights from the repository root."""

from dashboard.queries import read, by_area

homes, calendar, reviews = read("2026-09-17")
print("Listings, prices, mean price, median price, mean availability, reviews")
print(
    len(homes),
    homes.price.count(),
    round(homes.price.mean(), 2),
    homes.price.median(),
    round(homes.availability.mean(), 6),
    homes.reviews.sum(),
)
for key in ["district", "room_type"]:
    print(by_area(homes, key).to_string(index=False))
monthly = calendar.groupby("month")[["open_days", "days"]].sum()
print(monthly.assign(rate=monthly.open_days / monthly.days))
print(reviews.groupby("month").reviews.sum().tail(6))
