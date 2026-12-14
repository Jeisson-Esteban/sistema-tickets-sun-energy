"""Capa HTTP: cada módulo traduce solicitudes a llamadas de servicio, sin lógica de negocio."""
from flask import Flask

from aplicacion.rutas.autenticacion import rutas_autenticacion
from aplicacion.rutas.notificaciones import rutas_notificaciones
from aplicacion.rutas.reportes import rutas_reportes
from aplicacion.rutas.tickets import rutas_tickets
from aplicacion.rutas.usuarios import rutas_usuarios


def registrar_rutas(aplicacion: Flask) -> None:
    for grupo in (rutas_autenticacion, rutas_usuarios, rutas_tickets, rutas_notificaciones, rutas_reportes):
        aplicacion.register_blueprint(grupo)
