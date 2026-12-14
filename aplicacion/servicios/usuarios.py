"""Alta de usuarios: clientes (registro público), personal de soporte y administrador inicial."""
import sqlite3

from aplicacion import validaciones
from aplicacion.base_datos import BaseDatos
from aplicacion.dominio import (LONGITUD_MAXIMA_NOMBRE, ROL_ADMINISTRADOR, ROL_TECNICO,
                                ROLES_PERSONAL, Usuario)
from aplicacion.errores import Conflicto, PermisoDenegado, SolicitudInvalida
from aplicacion.seguridad import cifrar_contrasena


class ServicioUsuarios:
    def __init__(self, base_datos: BaseDatos, metodo_cifrado: str | None = None):
        self._bd = base_datos
        self._metodo_cifrado = metodo_cifrado

    def crear(self, datos: dict, rol: str) -> dict:
        nombre = validaciones.texto_obligatorio(datos, "nombre", LONGITUD_MAXIMA_NOMBRE)
        correo = validaciones.correo(datos)
        contrasena = validaciones.contrasena(datos)
        contrasena_hash = cifrar_contrasena(contrasena, self._metodo_cifrado)  # costoso: se calcula fuera del candado
        try:
            with self._bd.transaccion() as repos:
                if repos.usuarios.existe_correo(correo):
                    raise Conflicto("El correo ya está registrado")
                usuario_id = repos.usuarios.crear(nombre, correo, contrasena_hash, rol)
        except sqlite3.IntegrityError as error:
            raise Conflicto("El correo ya está registrado") from error
        return Usuario(usuario_id, nombre, correo, rol).a_diccionario()

    def crear_personal(self, actor: Usuario, datos: dict) -> dict:
        if not actor.es_administrador:
            raise PermisoDenegado("Solo el administrador crea personal de soporte")
        rol = datos.get("rol", ROL_TECNICO)
        if rol not in ROLES_PERSONAL:
            raise SolicitudInvalida("Rol inválido para personal de soporte")
        return self.crear(datos, rol)

    def asegurar_administrador(self, correo: str | None, contrasena: str | None) -> None:
        """Crea el administrador inicial si todavía no existe ninguno."""
        with self._bd.transaccion() as repos:
            if repos.usuarios.existe_administrador():
                return
        if not correo or not contrasena:
            raise RuntimeError(
                "No existe un administrador. Defina TICKETS_ADMINISTRADOR_CORREO y "
                "TICKETS_ADMINISTRADOR_CONTRASENA para crearlo en el primer arranque.")
        self.crear({"nombre": "Administrador", "correo": correo, "contrasena": contrasena},
                   ROL_ADMINISTRADOR)
