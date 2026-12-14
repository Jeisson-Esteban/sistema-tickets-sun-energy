"""Sistema de Gestión de Tickets de Soporte - Sun Energy.

API REST en Flask + SQLite. Roles: cliente, tecnico, administrador.

Capas:
    rutas/        HTTP: lee la solicitud y responde JSON (sin reglas de negocio)
    servicios/    casos de uso y control de permisos
    dominio.py    entidades, estados, transiciones y políticas de acceso
    repositorios.py / base_datos.py   persistencia en SQLite con transacciones
"""
from flask import Flask

from aplicacion.base_datos import BaseDatos
from aplicacion.configuracion import Configuracion
from aplicacion.errores import registrar_manejadores
from aplicacion.rutas import registrar_rutas
from aplicacion.seguridad import aplicar_cabeceras_seguridad
from aplicacion.servicios import construir_servicios


def crear_aplicacion(configuracion: Configuracion | None = None) -> Flask:
    configuracion = configuracion or Configuracion.desde_entorno()

    aplicacion = Flask(__name__)
    aplicacion.config.update(
        TESTING=configuracion.modo_pruebas,
        MAX_CONTENT_LENGTH=configuracion.tamano_maximo_solicitud,
    )
    aplicacion.json.ensure_ascii = False

    base_datos = BaseDatos(configuracion.ruta_base_datos)
    try:
        servicios = construir_servicios(base_datos, configuracion)
        servicios.usuarios.asegurar_administrador(configuracion.correo_administrador,
                                                  configuracion.contrasena_administrador)
    except Exception:
        base_datos.cerrar()
        raise

    aplicacion.extensions["base_datos"] = base_datos
    aplicacion.extensions["servicios"] = servicios

    registrar_rutas(aplicacion)
    registrar_manejadores(aplicacion)
    aplicacion.after_request(aplicar_cabeceras_seguridad)
    return aplicacion
