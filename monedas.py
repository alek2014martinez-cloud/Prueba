"""
Conversión entre la moneda base (córdobas, C$) y la moneda alterna (dólares, US$).

Módulo de lógica pura, sin dependencias de interfaz. Se utiliza sin cambios en la aplicación
de escritorio (Tkinter) y en la aplicación móvil (Kivy).

Convenciones:
  * Los precios y costos de los productos se almacenan siempre en la moneda base.
  * La tasa de cambio expresa cuántas unidades de la moneda base equivalen a una unidad de la
    moneda alterna (por ejemplo, 36.6243 C$ por 1 US$). Se guarda en la tabla «config» con la
    clave «tasa_cambio».
  * Las facturas se almacenan en la moneda en que se emitieron e incluyen la tasa aplicada,
    de modo que los reportes puedan expresarlas en moneda base sin pérdida de información.
  * Todo redondeo a centavos utiliza ROUND_HALF_UP.
"""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

CENTAVO = Decimal("0.01")
PRECISION_TASA = Decimal("0.0001")
TASA_MAXIMA = Decimal("100000")

BASE = "base"
ALTERNA = "alt"
SIMBOLO_BASE = "C$"
SIMBOLO_ALTERNA = "US$"
CLAVE_TASA = "tasa_cambio"


def leer_tasa(texto):
    """Convierte texto en una tasa de cambio. Acepta punto o coma decimal y hasta 4 decimales.

    Devuelve un Decimal mayor que cero. Lanza ValueError si el valor no es válido.
    """
    t = str(texto if texto is not None else "").strip().replace(" ", "")
    if not t:
        raise ValueError("Tasa de cambio vacía.")
    if "," in t:
        # La tasa no usa separador de miles: una única coma se interpreta como separador decimal.
        if "." in t or t.count(",") != 1:
            raise ValueError("Tasa de cambio no válida: %s" % texto)
        t = t.replace(",", ".")
    try:
        valor = Decimal(t)
    except InvalidOperation:
        raise ValueError("Tasa de cambio no válida: %s" % texto)
    if not valor.is_finite() or valor <= 0 or valor > TASA_MAXIMA:
        raise ValueError("Tasa de cambio fuera de rango: %s" % texto)
    if valor != valor.quantize(PRECISION_TASA):
        raise ValueError("La tasa admite hasta 4 decimales: %s" % texto)
    return valor.quantize(PRECISION_TASA)


def tasa_o_none(texto):
    """Igual que leer_tasa, pero devuelve None cuando el valor no es válido."""
    try:
        return leer_tasa(texto)
    except ValueError:
        return None


def texto_tasa(tasa):
    """Representación compacta de la tasa para mostrarla al usuario (sin ceros sobrantes)."""
    if tasa is None:
        return ""
    texto = format(Decimal(tasa).quantize(PRECISION_TASA), "f")
    if "." in texto:
        texto = texto.rstrip("0")
        if texto.endswith("."):
            texto += "00"
        elif len(texto.split(".")[1]) < 2:
            texto += "0"
    return texto


def redondear(valor):
    """Redondea a centavos con la regla comercial habitual (mitad hacia arriba)."""
    return Decimal(valor).quantize(CENTAVO, ROUND_HALF_UP)


def convertir(monto, desde, hasta, tasa):
    """Convierte un monto entre BASE y ALTERNA.

    desde y hasta valen BASE o ALTERNA. Si coinciden, el monto se devuelve sin alteraciones.
    Para cruzar de moneda se requiere una tasa válida (Decimal mayor que cero).
    """
    if desde not in (BASE, ALTERNA) or hasta not in (BASE, ALTERNA):
        raise ValueError("Moneda desconocida.")
    monto = Decimal(str(monto))
    if desde == hasta:
        return monto
    if tasa is None or Decimal(tasa) <= 0:
        raise ValueError("Se requiere una tasa de cambio válida.")
    tasa = Decimal(tasa)
    if desde == BASE:
        return redondear(monto / tasa)
    return redondear(monto * tasa)


def a_base(monto, moneda, tasa):
    """Lleva un monto expresado en «moneda» a la moneda base."""
    return convertir(monto, moneda, BASE, tasa)


def desde_base(monto, moneda, tasa):
    """Expresa en «moneda» un monto que está en moneda base."""
    return convertir(monto, BASE, moneda, tasa)


def simbolo(moneda, simbolo_base=SIMBOLO_BASE):
    """Símbolo que corresponde a la moneda activa."""
    return SIMBOLO_ALTERNA if moneda == ALTERNA else simbolo_base


def etiqueta_interruptor(simbolo_base=SIMBOLO_BASE):
    """Texto del interruptor de moneda, por ejemplo «C$ ⇄ US$»."""
    return "%s \u21c4 %s" % (simbolo_base, SIMBOLO_ALTERNA)
