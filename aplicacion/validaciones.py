"""Validación de los datos que llegan en las solicitudes (tipo, contenido y tamaño)."""
import re

from aplicacion import dominio
from aplicacion.errores import SolicitudInvalida

_PATRON_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def texto_obligatorio(datos: dict, campo: str, longitud_maxima: int) -> str:
    valor = datos.get(campo)
    if valor is None:
        valor = ""
    if not isinstance(valor, str):
        raise SolicitudInvalida(f"El campo '{campo}' debe ser texto")
    valor = valor.strip()
    if not valor:
        raise SolicitudInvalida(f"El campo '{campo}' es obligatorio")
    if len(valor) > longitud_maxima:
        raise SolicitudInvalida(f"El campo '{campo}' admite máximo {longitud_maxima} caracteres")
    return valor


def correo(datos: dict) -> str:
    valor = texto_obligatorio(datos, "correo", dominio.LONGITUD_MAXIMA_CORREO).lower()
    if not _PATRON_CORREO.match(valor):
        raise SolicitudInvalida("Correo inválido")
    return valor


def contrasena(datos: dict) -> str:
    valor = datos.get("contrasena")
    if not isinstance(valor, str) or not valor:
        raise SolicitudInvalida("El campo 'contrasena' es obligatorio")
    if len(valor) < dominio.LONGITUD_MINIMA_CONTRASENA:
        raise SolicitudInvalida(
            f"La contraseña debe tener al menos {dominio.LONGITUD_MINIMA_CONTRASENA} caracteres")
    if len(valor) > dominio.LONGITUD_MAXIMA_CONTRASENA:
        raise SolicitudInvalida(
            f"La contraseña admite máximo {dominio.LONGITUD_MAXIMA_CONTRASENA} caracteres")
    if not (any(c.isalpha() for c in valor) and any(c.isdigit() for c in valor)):
        raise SolicitudInvalida("La contraseña debe combinar letras y números")
    return valor


def opcion(valor, opciones, mensaje_error: str) -> str:
    if not isinstance(valor, str) or valor not in opciones:
        raise SolicitudInvalida(mensaje_error)
    return valor


def identificador(valor) -> int | None:
    """Devuelve el id si es un entero positivo; en otro caso None."""
    if isinstance(valor, bool) or not isinstance(valor, int) or valor <= 0:
        return None
    return valor
