from flask import Blueprint, jsonify

from aplicacion.rutas.comun import cuerpo_json, origen_solicitud, requiere_sesion, servicios, usuario_actual

rutas_autenticacion = Blueprint("autenticacion", __name__, url_prefix="/autenticacion")


@rutas_autenticacion.post("/registro")
def registrar():
    return jsonify(servicios().autenticacion.registrar_cliente(cuerpo_json())), 201


@rutas_autenticacion.post("/ingreso")
def ingresar():
    return jsonify(servicios().autenticacion.iniciar_sesion(cuerpo_json(), origen_solicitud()))


@rutas_autenticacion.post("/salida")
@requiere_sesion
def salir():
    servicios().autenticacion.cerrar_sesion(usuario_actual())
    return "", 204
