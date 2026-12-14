"""Errores de la aplicación y su traducción a respuestas HTTP en JSON."""
import logging

from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

registro = logging.getLogger(__name__)


class ErrorAplicacion(Exception):
    codigo_http = 400

    def __init__(self, mensaje: str):
        super().__init__(mensaje)
        self.mensaje = mensaje


class SolicitudInvalida(ErrorAplicacion):
    codigo_http = 400


class NoAutenticado(ErrorAplicacion):
    codigo_http = 401

    def __init__(self, mensaje: str = "No autenticado"):
        super().__init__(mensaje)


class PermisoDenegado(ErrorAplicacion):
    codigo_http = 403


class NoEncontrado(ErrorAplicacion):
    codigo_http = 404


class Conflicto(ErrorAplicacion):
    codigo_http = 409


class DemasiadosIntentos(ErrorAplicacion):
    codigo_http = 429


_MENSAJES_HTTP = {
    400: "Solicitud inválida",
    404: "Recurso no encontrado",
    405: "Método no permitido",
    413: "La solicitud supera el tamaño permitido",
    415: "Tipo de contenido no soportado",
}


def registrar_manejadores(aplicacion: Flask) -> None:
    @aplicacion.errorhandler(ErrorAplicacion)
    def manejar_error_aplicacion(error: ErrorAplicacion):
        return jsonify(error=error.mensaje), error.codigo_http

    @aplicacion.errorhandler(HTTPException)
    def manejar_error_http(error: HTTPException):
        codigo = error.code or 500
        return jsonify(error=_MENSAJES_HTTP.get(codigo, "Error en la solicitud")), codigo

    @aplicacion.errorhandler(Exception)
    def manejar_error_inesperado(error: Exception):
        # Se registra el detalle en el servidor; al cliente nunca se le expone la traza.
        registro.exception("Error no controlado: %s", error)
        return jsonify(error="Error interno del servidor"), 500
