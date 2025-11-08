"""
Formatting utilities for display
"""

def format_currency(value: float, symbol: str = "€") -> str:
    """
    Format number as currency with thousands separator
    Example: 23841.35 -> "23.841,35 €"
    """
    if value is None:
        return f"0,00 {symbol}"
    
    formatted = f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    
    return f"{formatted} {symbol}"

def format_percentage(value: float, decimals: int = 2) -> str:
    """
    Format number as percentage
    Example: 66.30 -> "66,30%"
    """
    if value is None:
        return "0,00%"
    
    if decimals == 2:
        formatted = f"{value:.2f}".replace(".", ",")
    elif decimals == 1:
        formatted = f"{value:.1f}".replace(".", ",")
    else:
        formatted = f"{value:.0f}"
    
    return f"{formatted}%"

def format_number(value: float, decimals: int = 2) -> str:
    """
    Format number with thousands separator
    Example: 23841.35 -> "23.841,35"
    """
    if value is None:
        return "0,00"
    
    if decimals == 0:
        formatted = f"{value:,.0f}".replace(",", ".")
    else:
        formatted = f"{value:,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    
    return formatted

def color_number(value: float, reverse: bool = False) -> str:
    """
    Return color class based on value (green for positive, red for negative)
    Set reverse=True for expenses (red for positive)
    """
    if value is None or value == 0:
        return ""
    
    if reverse:
        return "metric-negative" if value > 0 else "metric-positive"
    else:
        return "metric-positive" if value > 0 else "metric-negative"

def truncate_text(text: str, max_length: int = 50) -> str:
    """
    Truncate text to max_length and add ellipsis if needed
    """
    if text is None:
        return ""
    
    if len(text) <= max_length:
        return text
    
    return text[:max_length-3] + "..."

def format_nif(nif: str) -> str:
    """
    Format NIF (Spanish tax ID)
    Example: 12345678A -> 12.345.678-A
    """
    if not nif or len(nif) < 2:
        return nif
    
    numbers = nif[:-1]
    letter = nif[-1]
    
    if len(numbers) == 8:
        formatted = f"{numbers[0:2]}.{numbers[2:5]}.{numbers[5:8]}-{letter}"
        return formatted
    
    return nif
