"""Configuración de la aplicación, leída de variables de entorno.

Ningún secreto vive en el código: las credenciales del administrador inicial
se reciben por entorno (o explícitamente en las pruebas).
"""
import os
from dataclasses import dataclass


def _entero_entorno(nombre: str, por_defecto: int) -> int:
    valor = os.environ.get(nombre)
    if valor is None or valor.strip() == "":
        return por_defecto
    try:
        return int(valor)
    except ValueError as error:
        raise RuntimeError(f"La variable de entorno {nombre} debe ser un número entero") from error


@dataclass(frozen=True)
class Configuracion:
    ruta_base_datos: str = ":memory:"
    correo_administrador: str | None = None
    contrasena_administrador: str | None = None
    minutos_sesion: int = 480
    max_intentos_ingreso: int = 5
    minutos_bloqueo_ingreso: int = 15
    tamano_maximo_solicitud: int = 64 * 1024
    modo_pruebas: bool = False
    # Solo para acelerar las pruebas; en producción se exige el método por defecto (scrypt).
    metodo_cifrado_contrasena: str | None = None

    @classmethod
    def desde_entorno(cls) -> "Configuracion":
        return cls(
            ruta_base_datos=os.environ.get("TICKETS_RUTA_BD", "tickets.db"),
            correo_administrador=os.environ.get("TICKETS_ADMINISTRADOR_CORREO"),
            contrasena_administrador=os.environ.get("TICKETS_ADMINISTRADOR_CONTRASENA"),
            minutos_sesion=_entero_entorno("TICKETS_MINUTOS_SESION", 480),
            max_intentos_ingreso=_entero_entorno("TICKETS_MAX_INTENTOS_INGRESO", 5),
            minutos_bloqueo_ingreso=_entero_entorno("TICKETS_MINUTOS_BLOQUEO_INGRESO", 15),
        )
