from flask import Blueprint, jsonify

from aplicacion.rutas.comun import requiere_sesion, servicios, usuario_actual

rutas_reportes = Blueprint("reportes", __name__, url_prefix="/reportes")


@rutas_reportes.get("/metricas")
@requiere_sesion
def metricas():
    return jsonify(servicios().reportes.metricas(usuario_actual()))
