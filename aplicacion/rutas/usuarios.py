from flask import Blueprint, jsonify

from aplicacion.rutas.comun import cuerpo_json, requiere_sesion, servicios, usuario_actual

rutas_usuarios = Blueprint("usuarios", __name__, url_prefix="/usuarios")


@rutas_usuarios.post("")
@requiere_sesion
def crear_personal():
    """El administrador crea las cuentas del personal de soporte."""
    return jsonify(servicios().usuarios.crear_personal(usuario_actual(), cuerpo_json())), 201
