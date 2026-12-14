"""Conexión a SQLite, esquema y manejo de transacciones."""
import sqlite3
import threading
from contextlib import contextmanager

from aplicacion import dominio
from aplicacion.repositorios import Repositorios


def _lista_sql(valores) -> str:
    return ", ".join(f"'{v}'" for v in valores)


ESQUEMA = f"""
CREATE TABLE IF NOT EXISTS usuarios(
  id INTEGER PRIMARY KEY,
  nombre TEXT NOT NULL,
  correo TEXT UNIQUE NOT NULL,
  contrasena_hash TEXT NOT NULL,
  rol TEXT NOT NULL CHECK (rol IN ({_lista_sql(dominio.ROLES)})),
  token_hash TEXT UNIQUE,
  token_expira_en TEXT);
CREATE TABLE IF NOT EXISTS tickets(
  id INTEGER PRIMARY KEY,
  titulo TEXT NOT NULL,
  descripcion TEXT NOT NULL,
  prioridad TEXT NOT NULL CHECK (prioridad IN ({_lista_sql(dominio.PRIORIDADES)})),
  estado TEXT NOT NULL CHECK (estado IN ({_lista_sql(dominio.ESTADOS)})),
  cliente_id INTEGER NOT NULL REFERENCES usuarios(id),
  tecnico_id INTEGER REFERENCES usuarios(id),
  creado_en TEXT NOT NULL,
  cerrado_en TEXT);
CREATE TABLE IF NOT EXISTS comentarios(
  id INTEGER PRIMARY KEY,
  ticket_id INTEGER NOT NULL REFERENCES tickets(id),
  autor_id INTEGER NOT NULL REFERENCES usuarios(id),
  texto TEXT NOT NULL,
  creado_en TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS notificaciones(
  id INTEGER PRIMARY KEY,
  usuario_id INTEGER NOT NULL REFERENCES usuarios(id),
  ticket_id INTEGER NOT NULL REFERENCES tickets(id),
  canal TEXT NOT NULL CHECK (canal IN ({_lista_sql(dominio.CANALES_NOTIFICACION)})),
  mensaje TEXT NOT NULL,
  creado_en TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_tickets_cliente ON tickets(cliente_id);
CREATE INDEX IF NOT EXISTS idx_tickets_tecnico ON tickets(tecnico_id);
CREATE INDEX IF NOT EXISTS idx_comentarios_ticket ON comentarios(ticket_id);
CREATE INDEX IF NOT EXISTS idx_notificaciones_usuario ON notificaciones(usuario_id);
"""


class BaseDatos:
    """Una conexión compartida protegida por un candado.

    Cada operación de negocio corre dentro de `transaccion()`: se confirma completa
    o se revierte completa, y nunca se intercalan dos solicitudes concurrentes.
    """

    def __init__(self, ruta: str):
        self._conexion = sqlite3.connect(ruta, check_same_thread=False)
        self._conexion.row_factory = sqlite3.Row
        self._conexion.execute("PRAGMA foreign_keys = ON")
        self._conexion.executescript(ESQUEMA)
        self._candado = threading.RLock()

    @contextmanager
    def transaccion(self):
        with self._candado:
            try:
                yield Repositorios(self._conexion)
                self._conexion.commit()
            except BaseException:
                self._conexion.rollback()
                raise

    def cerrar(self) -> None:
        with self._candado:
            self._conexion.close()
