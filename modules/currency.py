"""Project currency conventions and indicative conversion helpers."""

from decimal import Decimal


COST_CURRENCY = "DZD"
EUR_TO_DZD_REFERENCE_RATE = Decimal("150")


def convert_eur_to_dzd(amount_eur: Decimal) -> Decimal:
    """Convert a demonstration amount using the project's indicative rate."""
    if not amount_eur.is_finite():
        raise ValueError("amount_eur must be finite.")
    return amount_eur * EUR_TO_DZD_REFERENCE_RATE
