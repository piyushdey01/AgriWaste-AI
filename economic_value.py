# ============================================================
# AGRIWASTE AI - ECONOMIC VALUE ESTIMATOR
# ============================================================

from typing import Dict


# ============================================================
# PROTOTYPE VALUE RANGES
# ============================================================
#
# IMPORTANT:
# These are prototype estimation bands, NOT live market prices.
#
# Actual residue value depends on:
# - moisture content
# - quality
# - contamination
# - transportation distance
# - local demand
# - processing requirements
# - buyer
# - season
#
# The values are intentionally represented as ranges rather
# than a single guaranteed price.
# ============================================================

VALUE_DATABASE = {

    "rice": {
        "Rice Straw": {
            "Mushroom Cultivation": (5, 10),
            "Composting": (2, 5),
            "Biomass Products": (6, 12),
            "Biofuel": (5, 10),
            "Animal Feed": (3, 7),
        }
    },

    "wheat": {
        "Wheat Straw": {
            "Animal Feed": (4, 8),
            "Composting": (2, 5),
            "Biomass Products": (5, 10),
            "Mushroom Cultivation": (5, 9),
            "Biofuel": (4, 8),
        }
    },

    "sugarcane": {
        "Sugarcane Bagasse & Crop Residues": {
            "Biomass Products": (3, 8),
            "Biofuel": (3, 7),
            "Industrial Applications": (4, 10),
            "Composting": (2, 5),
        }
    },

    "maize": {
        "Maize Stover": {
            "Animal Feed": (3, 7),
            "Composting": (2, 5),
            "Biomass Products": (4, 9),
            "Biofuel": (4, 8),
        }
    },

    "cotton": {
        "Cotton Stalks & Crop Residues": {
            "Biomass Products": (4, 9),
            "Composting": (2, 5),
            "Biofuel": (4, 8),
            "Industrial Applications": (5, 10),
        }
    },

    "coconut": {
        "Coconut Husk & Shell": {
            "Biomass Products": (6, 14),
            "Industrial Applications": (8, 18),
            "Biofuel": (5, 12),
            "Composting": (2, 5),
        }
    },

    "jute": {
        "Jute Sticks & Jute Residues": {
            "Biomass Products": (4, 10),
            "Industrial Applications": (6, 15),
            "Composting": (2, 5),
        }
    },

    "banana": {
        "Banana Pseudostem & Leaves": {
            "Composting": (1, 4),
            "Biomass Products": (3, 8),
            "Animal Feed": (2, 5),
        }
    },

    "soyabean": {
        "Soybean Stover": {
            "Animal Feed": (3, 7),
            "Composting": (2, 5),
            "Biomass Products": (4, 8),
        }
    },

    "jowar": {
        "Sorghum Stover": {
            "Animal Feed": (3, 7),
            "Composting": (2, 5),
            "Biomass Products": (4, 8),
        }
    },

    "Pearl_millet(bajra)": {
        "Pearl Millet Stover": {
            "Animal Feed": (3, 7),
            "Composting": (2, 5),
            "Biomass Products": (4, 8),
        }
    },
}


# ============================================================
# DEFAULT VALUE RANGE
# ============================================================

DEFAULT_PRICE_RANGE = (2, 5)


# ============================================================
# VALIDATE QUANTITY
# ============================================================

def validate_quantity(quantity_kg: float) -> float:
    """
    Validate and return waste quantity in kilograms.
    """

    try:
        quantity = float(quantity_kg)
    except (TypeError, ValueError):

        raise ValueError(
            "Quantity must be a valid number."
        )

    if quantity <= 0:

        raise ValueError(
            "Quantity must be greater than zero."
        )

    return quantity


# ============================================================
# GET PRICE RANGE
# ============================================================

def get_price_range(
    crop_name: str,
    waste_name: str,
    use_name: str
):

    crop_data = VALUE_DATABASE.get(
        crop_name
    )

    if not crop_data:
        return DEFAULT_PRICE_RANGE

    waste_data = crop_data.get(
        waste_name
    )

    if not waste_data:
        return DEFAULT_PRICE_RANGE

    return waste_data.get(
        use_name,
        DEFAULT_PRICE_RANGE
    )


# ============================================================
# ESTIMATE VALUE
# ============================================================

def estimate_value(
    crop_name: str,
    waste_name: str,
    use_name: str,
    quantity_kg: float
) -> Dict:

    quantity = validate_quantity(
        quantity_kg
    )

    min_price, max_price = get_price_range(
        crop_name,
        waste_name,
        use_name
    )

    minimum_value = quantity * min_price
    maximum_value = quantity * max_price

    return {
        "quantity_kg": quantity,

        "min_price_per_kg": min_price,

        "max_price_per_kg": max_price,

        "minimum_value": minimum_value,

        "maximum_value": maximum_value,

        "display_range": (
            f"₹{minimum_value:,.0f}"
            f" – "
            f"₹{maximum_value:,.0f}"
        )
    }


# ============================================================
# FORMAT CURRENCY
# ============================================================

def format_currency(value: float) -> str:

    return f"₹{value:,.0f}"


# ============================================================
# TEST
# ============================================================

def main():

    crop = "rice"

    waste = "Rice Straw"

    use = "Biomass Products"

    quantity = 500

    result = estimate_value(
        crop_name=crop,
        waste_name=waste,
        use_name=use,
        quantity_kg=quantity
    )

    print("\n" + "=" * 60)

    print(
        "AGRIWASTE AI - ECONOMIC VALUE TEST"
    )

    print("=" * 60)

    print(
        f"\nCrop: {crop}"
    )

    print(
        f"Waste: {waste}"
    )

    print(
        f"Use: {use}"
    )

    print(
        f"Quantity: "
        f"{result['quantity_kg']:,.0f} kg"
    )

    print(
        f"\nEstimated price range:"
        f"\n₹{result['min_price_per_kg']}"
        f" – "
        f"₹{result['max_price_per_kg']}"
        f" per kg"
    )

    print(
        f"\nEstimated gross value:"
        f"\n{result['display_range']}"
    )

    print(
        "\nNOTE:"
    )

    print(
        "This is a prototype estimate, "
        "not a live market quotation."
    )


if __name__ == "__main__":
    main()