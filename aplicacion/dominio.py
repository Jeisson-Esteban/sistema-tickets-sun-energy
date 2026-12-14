"""Reglas del negocio: roles, estados, prioridades, entidades y políticas de acceso.

Este módulo no depende de Flask ni de la base de datos.
"""
from dataclasses import asdict, dataclass
from datetime import datetime, timezone

# ---------------- Roles ----------------
ROL_CLIENTE = "cliente"
ROL_TECNICO = "tecnico"
ROL_ADMINISTRADOR = "administrador"
ROLES = (ROL_CLIENTE, ROL_TECNICO, ROL_ADMINISTRADOR)
ROLES_PERSONAL = (ROL_TECNICO, ROL_ADMINISTRADOR)

# ---------------- Ciclo de vida del ticket ----------------
ESTADO_ABIERTO = "abierto"
ESTADO_ASIGNADO = "asignado"
ESTADO_EN_PROGRESO = "en_progreso"
ESTADO_RESUELTO = "resuelto"
ESTADO_CERRADO = "cerrado"
ESTADOS = (ESTADO_ABIERTO, ESTADO_ASIGNADO, ESTADO_EN_PROGRESO, ESTADO_RESUELTO, ESTADO_CERRADO)
TRANSICIONES = {
    ESTADO_ABIERTO: {ESTADO_ASIGNADO},
    ESTADO_ASIGNADO: {ESTADO_EN_PROGRESO},
    ESTADO_EN_PROGRESO: {ESTADO_RESUELTO},
    ESTADO_RESUELTO: {ESTADO_CERRADO, ESTADO_EN_PROGRESO},
    ESTADO_CERRADO: set(),
}
ESTADOS_ASIGNABLES = (ESTADO_ABIERTO, ESTADO_ASIGNADO)

PRIORIDADES = ("baja", "media", "alta", "critica")
PRIORIDAD_POR_DEFECTO = "media"

CANALES_NOTIFICACION = ("correo", "aplicacion")

# ---------------- Límites de los datos de entrada ----------------
LONGITUD_MAXIMA_NOMBRE = 100
LONGITUD_MAXIMA_CORREO = 254
LONGITUD_MINIMA_CONTRASENA = 8
LONGITUD_MAXIMA_CONTRASENA = 128
LONGITUD_MAXIMA_TITULO = 200
LONGITUD_MAXIMA_DESCRIPCION = 5000
LONGITUD_MAXIMA_COMENTARIO = 2000


def ahora_utc() -> str:
    """Marca de tiempo ISO-8601 en UTC (formato fijo, comparable como texto)."""
    return datetime.now(timezone.utc).isoformat()


# ---------------- Entidades ----------------
@dataclass(frozen=True)
class Usuario:
    id: int
    nombre: str
    correo: str
    rol: str

    @property
    def es_administrador(self) -> bool:
        return self.rol == ROL_ADMINISTRADOR

    @property
    def es_tecnico(self) -> bool:
        return self.rol == ROL_TECNICO

    @property
    def es_cliente(self) -> bool:
        return self.rol == ROL_CLIENTE

    def a_diccionario(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class Ticket:
    id: int
    titulo: str
    descripcion: str
    prioridad: str
    estado: str
    cliente_id: int
    tecnico_id: int | None
    creado_en: str
    cerrado_en: str | None

    def a_diccionario(self) -> dict:
        return asdict(self)


# ---------------- Políticas de acceso ----------------
def puede_ver_ticket(usuario: Usuario, ticket: Ticket) -> bool:
    if usuario.es_administrador:
        return True
    if usuario.es_tecnico:
        return ticket.tecnico_id == usuario.id
    return ticket.cliente_id == usuario.id


def puede_cambiar_estado(usuario: Usuario, ticket: Ticket, nuevo_estado: str) -> bool:
    """Cerrar lo hace el cliente dueño o el administrador; el resto, el técnico asignado."""
    if nuevo_estado == ESTADO_CERRADO:
        return usuario.es_administrador or ticket.cliente_id == usuario.id
    return usuario.es_tecnico and ticket.tecnico_id == usuario.id


def transicion_permitida(estado_actual: str, nuevo_estado: str) -> bool:
    return nuevo_estado in TRANSICIONES.get(estado_actual, set())
