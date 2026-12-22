"""Inspect list prices. Review changes manually before updating scenarios.py."""

import requests

for predicate, product, meters in [
    (
        "serviceName eq 'Storage' and skuName eq 'Hot LRS'",
        "General Block Blob v2",
        {"Hot LRS Data Stored", "Hot LRS Write Operations", "Hot Read Operations"},
    ),
    (
        "serviceName eq 'Virtual Machines' and armSkuName eq 'Standard_D4as_v5'",
        "Virtual Machines Dasv5 Series",
        {"D4as v5"},
    ),
]:
    filters = (
        "armRegionName eq 'westeurope' and priceType eq 'Consumption' and " + predicate
    )
    response = requests.get(
        "https://prices.azure.com/api/retail/prices",
        params={"$filter": filters},
        timeout=35,
    )
    response.raise_for_status()
    found = set()
    for item in response.json()["Items"]:
        if (
            item["productName"] == product
            and item["meterName"] in meters
            and item["tierMinimumUnits"] == 0
        ):
            found.add(item["meterName"])
            print(
                product,
                item["meterName"],
                item["retailPrice"],
                item["unitOfMeasure"],
                item["effectiveStartDate"],
            )
    if found != meters:
        raise RuntimeError(f"Check Azure meter names or pagination for {meters-found}")
