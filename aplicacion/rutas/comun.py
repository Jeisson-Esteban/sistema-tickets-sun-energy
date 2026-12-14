"""Utilidades compartidas por las rutas HTTP."""
from functools import wraps

from flask import current_app, g, request

from aplicacion.errores import NoAutenticado, SolicitudInvalida
from aplicacion.seguridad import extraer_token
from aplicacion.servicios import Servicios


def servicios() -> Servicios:
    return current_app.extensions["servicios"]


def usuario_actual():
    return g.usuario


def cuerpo_json() -> dict:
    """Cuerpo JSON de la solicitud; vacío si no hay, error si no es un objeto."""
    datos = request.get_json(silent=True)
    if datos is None:
        return {}
    if not isinstance(datos, dict):
        raise SolicitudInvalida("El cuerpo de la solicitud debe ser un objeto JSON")
    return datos


def origen_solicitud() -> str:
    # Se usa la IP de la conexión. Si la API queda detrás de un proxy inverso, configure
    # werkzeug.middleware.proxy_fix.ProxyFix con el número exacto de proxies de confianza.
    return request.remote_addr or "desconocido"


def requiere_sesion(vista):
    """Exige un token de sesión válido y deja el usuario autenticado en `g.usuario`."""

    @wraps(vista)
    def envoltura(*args, **kwargs):
        token = extraer_token(request.headers.get("Authorization", ""))
        usuario = servicios().autenticacion.usuario_por_token(token) if token else None
        if usuario is None:
            raise NoAutenticado()
        g.usuario = usuario
        return vista(*args, **kwargs)

    return envoltura
