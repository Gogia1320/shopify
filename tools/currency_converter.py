"""
Currency Converter Tool
=======================
Converts an amount from one currency to another using mock exchange rates.
In production, this could be swapped for a live API call (e.g. exchangerate-api.com).
"""


# ---------------------------------------------------------------------------
# Mock exchange-rate table (rates relative to 1 USD)
# ---------------------------------------------------------------------------
_RATES_TO_USD: dict[str, float] = {
    "USD": 1.0,
    "EUR": 0.92,
    "GBP": 0.79,
    "JPY": 149.50,
    "INR": 83.10,
    "AUD": 1.53,
    "CAD": 1.36,
    "CHF": 0.88,
    "CNY": 7.24,
    "SGD": 1.34,
    "THB": 35.60,
    "MXN": 17.15,
    "BRL": 4.97,
    "ZAR": 18.90,
    "AED": 3.67,
    "KRW": 1320.0,
    "NZD": 1.63,
    "SEK": 10.42,
    "NOK": 10.55,
    "DKK": 6.88,
}


def currency_converter(
    amount: float,
    from_currency: str,
    to_currency: str,
) -> dict:
    """Convert *amount* from *from_currency* to *to_currency*.

    Args:
        amount:        The monetary amount to convert.
        from_currency: ISO-4217 currency code of the source currency (e.g. "USD").
        to_currency:   ISO-4217 currency code of the target currency (e.g. "EUR").

    Returns:
        A dict with the following keys:
            - original_amount  (float): the input amount
            - from             (str):   source currency code
            - to               (str):   target currency code
            - rate             (float): applied exchange rate
            - converted_amount (float): result after conversion

    Raises:
        ValueError: If either currency code is not supported.
    """
    from_currency = from_currency.upper().strip()
    to_currency = to_currency.upper().strip()

    if from_currency not in _RATES_TO_USD:
        raise ValueError(
            f"Unsupported source currency: {from_currency}. "
            f"Supported: {', '.join(sorted(_RATES_TO_USD))}"
        )
    if to_currency not in _RATES_TO_USD:
        raise ValueError(
            f"Unsupported target currency: {to_currency}. "
            f"Supported: {', '.join(sorted(_RATES_TO_USD))}"
        )

    # Convert: source → USD → target
    amount_in_usd = amount / _RATES_TO_USD[from_currency]
    converted = amount_in_usd * _RATES_TO_USD[to_currency]
    rate = converted / amount if amount != 0 else 0.0

    return {
        "original_amount": round(amount, 2),
        "from": from_currency,
        "to": to_currency,
        "rate": round(rate, 6),
        "converted_amount": round(converted, 2),
    }
