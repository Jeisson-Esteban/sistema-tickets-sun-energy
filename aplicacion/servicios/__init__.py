"""Capa de servicios: casos de uso del negocio, independientes de HTTP."""
from dataclasses import dataclass

from aplicacion.base_datos import BaseDatos
from aplicacion.configuracion import Configuracion
from aplicacion.seguridad import LimitadorIntentos
from aplicacion.servicios.autenticacion import ServicioAutenticacion
from aplicacion.servicios.notificaciones import ServicioNotificaciones
from aplicacion.servicios.reportes import ServicioReportes
from aplicacion.servicios.tickets import ServicioTickets
from aplicacion.servicios.usuarios import ServicioUsuarios


@dataclass(frozen=True)
class Servicios:
    usuarios: ServicioUsuarios
    autenticacion: ServicioAutenticacion
    tickets: ServicioTickets
    notificaciones: ServicioNotificaciones
    reportes: ServicioReportes


def construir_servicios(base_datos: BaseDatos, configuracion: Configuracion) -> Servicios:
    if configuracion.metodo_cifrado_contrasena and not configuracion.modo_pruebas:
        raise RuntimeError("Solo el modo pruebas permite cambiar el método de cifrado de contraseñas")
    usuarios = ServicioUsuarios(base_datos, configuracion.metodo_cifrado_contrasena)
    limitador = LimitadorIntentos(configuracion.max_intentos_ingreso,
                                  configuracion.minutos_bloqueo_ingreso * 60)
    return Servicios(
        usuarios=usuarios,
        autenticacion=ServicioAutenticacion(base_datos, usuarios, limitador, configuracion.minutos_sesion),
        tickets=ServicioTickets(base_datos),
        notificaciones=ServicioNotificaciones(base_datos),
        reportes=ServicioReportes(base_datos),
    )
