# Bunny Dynamic Plugin Template
# Any file inside the plugins/ folder is scanned at startup.
# Define your functions and expose them in the 'bunny_tools' list.

def calculate_investment_compound(principal: float, rate: float, years: int) -> str:
    """Calculates compound interest for personal finance planning."""
    try:
        # A = P(1 + r/n)^nt
        amount = principal * (1 + (rate / 100)) ** years
        interest = amount - principal
        return f"Compound Interest calculation:\n- Principal: ${principal:,.2f}\n- Rate: {rate}%\n- Years: {years}\n- Total Interest Earned: ${interest:,.2f}\n- Final Balance: ${amount:,.2f}"
    except Exception as e:
        return f"Calculation failed: {str(e)}"

# The dynamic loader checks for this variable
bunny_tools = [
    {
        "name": "calculate_investment_compound",
        "func": calculate_investment_compound,
        "desc": "Calculates compound interest yield on personal investments.",
        "parameters": {
            "type": "object",
            "properties": {
                "principal": {"type": "number", "description": "Starting deposit amount"},
                "rate": {"type": "number", "description": "Annual interest rate percentage (e.g. 5.5)"},
                "years": {"type": "integer", "description": "Investment duration term in years"}
            },
            "required": ["principal", "rate", "years"]
        }
    }
]
