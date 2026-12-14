"""Registro de clientes, inicio y cierre de sesión, y resolución del usuario por token."""
from datetime import datetime, timedelta, timezone

from aplicacion.base_datos import BaseDatos
from aplicacion.dominio import ROL_CLIENTE, Usuario, ahora_utc
from aplicacion.errores import DemasiadosIntentos, NoAutenticado, PermisoDenegado
from aplicacion.seguridad import LimitadorIntentos, generar_token, huella_token, verificar_contrasena
from aplicacion.servicios.usuarios import ServicioUsuarios

_MENSAJE_CREDENCIALES = "Credenciales inválidas"


class ServicioAutenticacion:
    def __init__(self, base_datos: BaseDatos, usuarios: ServicioUsuarios,
                 limitador: LimitadorIntentos, minutos_sesion: int):
        self._bd = base_datos
        self._usuarios = usuarios
        self._limitador = limitador
        self._duracion_sesion = timedelta(minutes=minutos_sesion)

    def registrar_cliente(self, datos: dict) -> dict:
        """El registro público solo puede crear clientes."""
        if datos.get("rol", ROL_CLIENTE) != ROL_CLIENTE:
            raise PermisoDenegado("El registro público solo crea clientes")
        return self._usuarios.crear(datos, ROL_CLIENTE)

    def iniciar_sesion(self, datos: dict, origen: str) -> dict:
        correo, contrasena = datos.get("correo"), datos.get("contrasena")
        if not isinstance(correo, str) or not isinstance(contrasena, str):
            raise NoAutenticado(_MENSAJE_CREDENCIALES)
        correo = correo.strip().lower()
        clave_limite = f"{origen}|{correo}"
        if self._limitador.esta_bloqueado(clave_limite):
            raise DemasiadosIntentos("Demasiados intentos fallidos. Intente de nuevo más tarde")

        with self._bd.transaccion() as repos:
            credenciales = repos.usuarios.buscar_credenciales(correo)
        usuario, contrasena_hash = credenciales if credenciales else (None, None)
        if not verificar_contrasena(contrasena_hash, contrasena):
            self._limitador.registrar_fallo(clave_limite)
            raise NoAutenticado(_MENSAJE_CREDENCIALES)

        self._limitador.reiniciar(clave_limite)
        token = generar_token()
        expira_en = (datetime.now(timezone.utc) + self._duracion_sesion).isoformat()
        with self._bd.transaccion() as repos:
            repos.usuarios.guardar_sesion(usuario.id, huella_token(token), expira_en)
        return {"token": token, "rol": usuario.rol, "id": usuario.id, "expira_en": expira_en}

    def cerrar_sesion(self, usuario: Usuario) -> None:
        with self._bd.transaccion() as repos:
            repos.usuarios.eliminar_sesion(usuario.id)

    def usuario_por_token(self, token: str) -> Usuario | None:
        with self._bd.transaccion() as repos:
            return repos.usuarios.buscar_por_sesion(huella_token(token), ahora_utc())
