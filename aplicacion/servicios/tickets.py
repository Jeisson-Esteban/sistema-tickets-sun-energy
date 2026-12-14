"""Casos de uso de tickets: creación, consulta, asignación, cambios de estado y comentarios."""
from aplicacion import dominio, validaciones
from aplicacion.base_datos import BaseDatos
from aplicacion.dominio import Ticket, Usuario, ahora_utc
from aplicacion.errores import Conflicto, NoEncontrado, PermisoDenegado, SolicitudInvalida
from aplicacion.repositorios import Repositorios
from aplicacion.servicios.notificaciones import notificar


def _obtener_ticket(repos: Repositorios, ticket_id: int) -> Ticket:
    ticket = repos.tickets.buscar(ticket_id)
    if not ticket:
        raise NoEncontrado("Ticket no encontrado")
    return ticket


def _obtener_ticket_visible(repos: Repositorios, actor: Usuario, ticket_id: int) -> Ticket:
    ticket = _obtener_ticket(repos, ticket_id)
    if not dominio.puede_ver_ticket(actor, ticket):
        raise PermisoDenegado("Sin permiso sobre este ticket")
    return ticket


class ServicioTickets:
    def __init__(self, base_datos: BaseDatos):
        self._bd = base_datos

    def crear(self, actor: Usuario, datos: dict) -> dict:
        if not actor.es_cliente:
            raise PermisoDenegado("Solo los clientes crean tickets")
        titulo = validaciones.texto_obligatorio(datos, "titulo", dominio.LONGITUD_MAXIMA_TITULO)
        descripcion = validaciones.texto_obligatorio(datos, "descripcion", dominio.LONGITUD_MAXIMA_DESCRIPCION)
        prioridad = validaciones.opcion(datos.get("prioridad", dominio.PRIORIDAD_POR_DEFECTO),
                                        dominio.PRIORIDADES, "Prioridad inválida")
        with self._bd.transaccion() as repos:
            ticket_id = repos.tickets.crear(titulo, descripcion, prioridad, dominio.ESTADO_ABIERTO,
                                            actor.id, ahora_utc())
        return {"id": ticket_id, "estado": dominio.ESTADO_ABIERTO}

    def listar(self, actor: Usuario) -> list[dict]:
        with self._bd.transaccion() as repos:
            if actor.es_administrador:
                tickets = repos.tickets.listar_todos()
            elif actor.es_tecnico:
                tickets = repos.tickets.listar_por_tecnico(actor.id)
            else:
                tickets = repos.tickets.listar_por_cliente(actor.id)
        return [t.a_diccionario() for t in tickets]

    def detalle(self, actor: Usuario, ticket_id: int) -> dict:
        with self._bd.transaccion() as repos:
            ticket = _obtener_ticket_visible(repos, actor, ticket_id)
            comentarios = repos.comentarios.listar_por_ticket(ticket_id)
        return {"ticket": ticket.a_diccionario(), "comentarios": comentarios}

    def asignar(self, actor: Usuario, ticket_id: int, datos: dict) -> dict:
        if not actor.es_administrador:
            raise PermisoDenegado("Solo el administrador asigna tickets")
        with self._bd.transaccion() as repos:
            ticket = _obtener_ticket(repos, ticket_id)
            tecnico_id = validaciones.identificador(datos.get("tecnico_id"))
            tecnico = tecnico_id and repos.usuarios.buscar_por_id_y_rol(tecnico_id, dominio.ROL_TECNICO)
            if not tecnico:
                raise SolicitudInvalida("Técnico inválido")
            if ticket.estado not in dominio.ESTADOS_ASIGNABLES:
                raise Conflicto("Solo se asignan tickets abiertos o asignados")
            repos.tickets.asignar(ticket_id, tecnico.id, dominio.ESTADO_ASIGNADO)
            notificar(repos, tecnico.id, ticket_id, f"Se le asignó el ticket #{ticket_id}")
            notificar(repos, ticket.cliente_id, ticket_id, f"Su ticket #{ticket_id} fue asignado a un técnico")
        return {"id": ticket_id, "estado": dominio.ESTADO_ASIGNADO, "tecnico_id": tecnico.id}

    def cambiar_estado(self, actor: Usuario, ticket_id: int, datos: dict) -> dict:
        with self._bd.transaccion() as repos:
            ticket = _obtener_ticket(repos, ticket_id)
            nuevo_estado = validaciones.opcion(datos.get("estado"), dominio.ESTADOS, "Estado inválido")
            if not dominio.puede_cambiar_estado(actor, ticket, nuevo_estado):
                raise PermisoDenegado("Sin permiso para cambiar el estado")
            if not dominio.transicion_permitida(ticket.estado, nuevo_estado):
                raise Conflicto(f"Transición no permitida: {ticket.estado} -> {nuevo_estado}")
            cerrado_en = ahora_utc() if nuevo_estado == dominio.ESTADO_CERRADO else None
            repos.tickets.cambiar_estado(ticket_id, nuevo_estado, cerrado_en)
            notificar(repos, ticket.cliente_id, ticket_id, f"Su ticket #{ticket_id} cambió a {nuevo_estado}")
        return {"id": ticket_id, "estado": nuevo_estado}

    def comentar(self, actor: Usuario, ticket_id: int, datos: dict) -> dict:
        with self._bd.transaccion() as repos:
            ticket = _obtener_ticket_visible(repos, actor, ticket_id)
            texto = validaciones.texto_obligatorio(datos, "texto", dominio.LONGITUD_MAXIMA_COMENTARIO)
            comentario_id = repos.comentarios.crear(ticket_id, actor.id, texto, ahora_utc())
            # Si comenta el cliente se avisa al técnico; si comenta el personal, al cliente.
            destinatario = ticket.cliente_id if actor.id != ticket.cliente_id else ticket.tecnico_id
            if destinatario:
                notificar(repos, destinatario, ticket_id, f"Nuevo comentario en el ticket #{ticket_id}")
        return {"id": comentario_id}
