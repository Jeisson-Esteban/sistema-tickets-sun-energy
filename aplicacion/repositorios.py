"""Acceso a datos. Todas las consultas son parametrizadas (sin concatenar datos del usuario)."""
import sqlite3

from aplicacion.dominio import ROL_ADMINISTRADOR, Ticket, Usuario

_COLUMNAS_USUARIO = "id, nombre, correo, rol"
_COLUMNAS_TICKET = ("id, titulo, descripcion, prioridad, estado, cliente_id, tecnico_id, "
                    "creado_en, cerrado_en")


def _a_usuario(fila) -> Usuario | None:
    return Usuario(**dict(fila)) if fila else None


def _a_ticket(fila) -> Ticket | None:
    return Ticket(**dict(fila)) if fila else None


class RepositorioUsuarios:
    def __init__(self, conexion: sqlite3.Connection):
        self._conexion = conexion

    def existe_administrador(self) -> bool:
        return self._conexion.execute(
            "SELECT 1 FROM usuarios WHERE rol = ?", (ROL_ADMINISTRADOR,)).fetchone() is not None

    def existe_correo(self, correo: str) -> bool:
        return self._conexion.execute(
            "SELECT 1 FROM usuarios WHERE correo = ?", (correo,)).fetchone() is not None

    def buscar_por_id_y_rol(self, usuario_id: int, rol: str) -> Usuario | None:
        return _a_usuario(self._conexion.execute(
            f"SELECT {_COLUMNAS_USUARIO} FROM usuarios WHERE id = ? AND rol = ?",
            (usuario_id, rol)).fetchone())

    def buscar_credenciales(self, correo: str) -> tuple[Usuario, str] | None:
        fila = self._conexion.execute(
            f"SELECT {_COLUMNAS_USUARIO}, contrasena_hash FROM usuarios WHERE correo = ?",
            (correo,)).fetchone()
        if not fila:
            return None
        datos = dict(fila)
        contrasena_hash = datos.pop("contrasena_hash")
        return Usuario(**datos), contrasena_hash

    def buscar_por_sesion(self, token_hash: str, momento: str) -> Usuario | None:
        return _a_usuario(self._conexion.execute(
            f"SELECT {_COLUMNAS_USUARIO} FROM usuarios WHERE token_hash = ? AND token_expira_en > ?",
            (token_hash, momento)).fetchone())

    def crear(self, nombre: str, correo: str, contrasena_hash: str, rol: str) -> int:
        cursor = self._conexion.execute(
            "INSERT INTO usuarios(nombre, correo, contrasena_hash, rol) VALUES(?, ?, ?, ?)",
            (nombre, correo, contrasena_hash, rol))
        return cursor.lastrowid

    def guardar_sesion(self, usuario_id: int, token_hash: str, expira_en: str) -> None:
        self._conexion.execute(
            "UPDATE usuarios SET token_hash = ?, token_expira_en = ? WHERE id = ?",
            (token_hash, expira_en, usuario_id))

    def eliminar_sesion(self, usuario_id: int) -> None:
        self._conexion.execute(
            "UPDATE usuarios SET token_hash = NULL, token_expira_en = NULL WHERE id = ?", (usuario_id,))


class RepositorioTickets:
    def __init__(self, conexion: sqlite3.Connection):
        self._conexion = conexion

    def crear(self, titulo: str, descripcion: str, prioridad: str, estado: str,
              cliente_id: int, creado_en: str) -> int:
        cursor = self._conexion.execute(
            "INSERT INTO tickets(titulo, descripcion, prioridad, estado, cliente_id, creado_en) "
            "VALUES(?, ?, ?, ?, ?, ?)",
            (titulo, descripcion, prioridad, estado, cliente_id, creado_en))
        return cursor.lastrowid

    def buscar(self, ticket_id: int) -> Ticket | None:
        return _a_ticket(self._conexion.execute(
            f"SELECT {_COLUMNAS_TICKET} FROM tickets WHERE id = ?", (ticket_id,)).fetchone())

    def listar_todos(self) -> list[Ticket]:
        filas = self._conexion.execute(f"SELECT {_COLUMNAS_TICKET} FROM tickets ORDER BY id").fetchall()
        return [_a_ticket(f) for f in filas]

    def listar_por_cliente(self, cliente_id: int) -> list[Ticket]:
        filas = self._conexion.execute(
            f"SELECT {_COLUMNAS_TICKET} FROM tickets WHERE cliente_id = ? ORDER BY id",
            (cliente_id,)).fetchall()
        return [_a_ticket(f) for f in filas]

    def listar_por_tecnico(self, tecnico_id: int) -> list[Ticket]:
        filas = self._conexion.execute(
            f"SELECT {_COLUMNAS_TICKET} FROM tickets WHERE tecnico_id = ? ORDER BY id",
            (tecnico_id,)).fetchall()
        return [_a_ticket(f) for f in filas]

    def asignar(self, ticket_id: int, tecnico_id: int, estado: str) -> None:
        self._conexion.execute(
            "UPDATE tickets SET tecnico_id = ?, estado = ? WHERE id = ?", (tecnico_id, estado, ticket_id))

    def cambiar_estado(self, ticket_id: int, estado: str, cerrado_en: str | None) -> None:
        self._conexion.execute(
            "UPDATE tickets SET estado = ?, cerrado_en = COALESCE(?, cerrado_en) WHERE id = ?",
            (estado, cerrado_en, ticket_id))


class RepositorioComentarios:
    def __init__(self, conexion: sqlite3.Connection):
        self._conexion = conexion

    def crear(self, ticket_id: int, autor_id: int, texto: str, creado_en: str) -> int:
        cursor = self._conexion.execute(
            "INSERT INTO comentarios(ticket_id, autor_id, texto, creado_en) VALUES(?, ?, ?, ?)",
            (ticket_id, autor_id, texto, creado_en))
        return cursor.lastrowid

    def listar_por_ticket(self, ticket_id: int) -> list[dict]:
        filas = self._conexion.execute(
            "SELECT id, ticket_id, autor_id, texto, creado_en FROM comentarios "
            "WHERE ticket_id = ? ORDER BY id", (ticket_id,)).fetchall()
        return [dict(f) for f in filas]


class RepositorioNotificaciones:
    def __init__(self, conexion: sqlite3.Connection):
        self._conexion = conexion

    def crear(self, usuario_id: int, ticket_id: int, canal: str, mensaje: str, creado_en: str) -> None:
        self._conexion.execute(
            "INSERT INTO notificaciones(usuario_id, ticket_id, canal, mensaje, creado_en) "
            "VALUES(?, ?, ?, ?, ?)",
            (usuario_id, ticket_id, canal, mensaje, creado_en))

    def listar_por_usuario(self, usuario_id: int) -> list[dict]:
        filas = self._conexion.execute(
            "SELECT id, ticket_id, canal, mensaje, creado_en FROM notificaciones "
            "WHERE usuario_id = ? ORDER BY id", (usuario_id,)).fetchall()
        return [dict(f) for f in filas]


class Repositorios:
    """Agrupa los repositorios que comparten la conexión de una misma transacción."""

    def __init__(self, conexion: sqlite3.Connection):
        self.conexion = conexion
        self.usuarios = RepositorioUsuarios(conexion)
        self.tickets = RepositorioTickets(conexion)
        self.comentarios = RepositorioComentarios(conexion)
        self.notificaciones = RepositorioNotificaciones(conexion)
