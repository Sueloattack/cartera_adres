# modules/utils.py

def format_cop(valor):
    """
    Formatea un número como pesos colombianos (COP), sin decimales
    y con puntos como separadores de miles.
    Ej: 1500000 -> $1.500.000
    """
    if valor is None or not isinstance(valor, (int, float)):
        return "$0"
    
    # Formatea a entero, luego a string con comas, y finalmente reemplaza comas por puntos.
    return f"${int(valor):,}".replace(",", ".")