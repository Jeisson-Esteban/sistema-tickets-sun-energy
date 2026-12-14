"""Notificaciones por correo y en la aplicación."""
from aplicacion.base_datos import BaseDatos
from aplicacion.dominio import CANALES_NOTIFICACION, Usuario, ahora_utc
from aplicacion.repositorios import Repositorios


def notificar(repos: Repositorios, usuario_id: int, ticket_id: int, mensaje: str) -> None:
    """Registra el aviso en todos los canales, dentro de la transacción en curso."""
    momento = ahora_utc()
    for canal in CANALES_NOTIFICACION:
        repos.notificaciones.crear(usuario_id, ticket_id, canal, mensaje, momento)


class ServicioNotificaciones:
    def __init__(self, base_datos: BaseDatos):
        self._bd = base_datos

    def listar(self, actor: Usuario) -> list[dict]:
        with self._bd.transaccion() as repos:
            return repos.notificaciones.listar_por_usuario(actor.id)
