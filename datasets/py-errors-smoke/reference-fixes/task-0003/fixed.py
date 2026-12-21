def city_of(address):
    geo = address.get("geo") or {}
    return geo.get("city", "unknown")
