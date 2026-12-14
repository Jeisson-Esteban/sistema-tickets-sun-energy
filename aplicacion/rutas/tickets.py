from flask import Blueprint, jsonify

from aplicacion.rutas.comun import cuerpo_json, requiere_sesion, servicios, usuario_actual

rutas_tickets = Blueprint("tickets", __name__, url_prefix="/tickets")


@rutas_tickets.post("")
@requiere_sesion
def crear():
    return jsonify(servicios().tickets.crear(usuario_actual(), cuerpo_json())), 201


@rutas_tickets.get("")
@requiere_sesion
def listar():
    return jsonify(servicios().tickets.listar(usuario_actual()))


@rutas_tickets.get("/<int:ticket_id>")
@requiere_sesion
def detalle(ticket_id: int):
    return jsonify(servicios().tickets.detalle(usuario_actual(), ticket_id))


@rutas_tickets.put("/<int:ticket_id>/asignar")
@requiere_sesion
def asignar(ticket_id: int):
    return jsonify(servicios().tickets.asignar(usuario_actual(), ticket_id, cuerpo_json()))


@rutas_tickets.patch("/<int:ticket_id>/estado")
@requiere_sesion
def cambiar_estado(ticket_id: int):
    return jsonify(servicios().tickets.cambiar_estado(usuario_actual(), ticket_id, cuerpo_json()))


@rutas_tickets.post("/<int:ticket_id>/comentarios")
@requiere_sesion
def comentar(ticket_id: int):
    return jsonify(servicios().tickets.comentar(usuario_actual(), ticket_id, cuerpo_json())), 201
