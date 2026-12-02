"""Conservative Amadeus Product geography to HEW dataset fields.

This is a partial adapter, not a complete Product-to-HEW crosswalk. Only
whole, reviewed descriptors are classified; unknown text remains available
as spatial coverage for manual review.
"""

from collections.abc import Mapping


_DESCRIPTOR_REGIONS = {
    "global": ("global_or_unspecified_location",),
    "contiguous united states": ("united_states",),
    "conterminous united states": ("united_states",),
    "united states": ("united_states",),
    "africa": ("africa",),
    "antarctica": ("antarctica",),
    "asia": ("asia",),
    "australasia": ("australasia",),
    "europe": ("europe",),
}


def product_geography_to_hew(product: Mapping) -> dict:
    """Return HEW geography fields from a Product's coverage descriptor.

    No classification is inferred from a bounding box, a partial match, or
    missing/ambiguous text. The exact source descriptor is preserved.
    """
    descriptor = product.get("spatial_extent_descriptor")
    if not isinstance(descriptor, str) or not descriptor.strip():
        return {}
    result = {"spatial_coverage": descriptor}
    normalized = " ".join(descriptor.casefold().split())
    if regions := _DESCRIPTOR_REGIONS.get(normalized):
        result["geographic_locations"] = list(regions)
    return result
