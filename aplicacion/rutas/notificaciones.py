from flask import Blueprint, jsonify

from aplicacion.rutas.comun import requiere_sesion, servicios, usuario_actual

rutas_notificaciones = Blueprint("notificaciones", __name__, url_prefix="/notificaciones")


@rutas_notificaciones.get("")
@requiere_sesion
def listar():
    return jsonify(servicios().notificaciones.listar(usuario_actual()))
