"""Métricas de gestión para el administrador."""
from datetime import datetime

from aplicacion import dominio
from aplicacion.base_datos import BaseDatos
from aplicacion.dominio import Usuario
from aplicacion.errores import PermisoDenegado


class ServicioReportes:
    def __init__(self, base_datos: BaseDatos):
        self._bd = base_datos

    def metricas(self, actor: Usuario) -> dict:
        if not actor.es_administrador:
            raise PermisoDenegado("Solo el administrador ve los reportes")
        with self._bd.transaccion() as repos:
            tickets = repos.tickets.listar_todos()

        por_estado = {estado: sum(1 for t in tickets if t.estado == estado) for estado in dominio.ESTADOS}
        horas_resolucion = [
            (datetime.fromisoformat(t.cerrado_en) - datetime.fromisoformat(t.creado_en)).total_seconds() / 3600
            for t in tickets if t.cerrado_en
        ]
        promedio = round(sum(horas_resolucion) / len(horas_resolucion), 2) if horas_resolucion else 0.0

        por_tecnico: dict[str, dict] = {}
        for t in tickets:
            if t.tecnico_id:
                resumen = por_tecnico.setdefault(str(t.tecnico_id), {"asignados": 0, "cerrados": 0})
                resumen["asignados"] += 1
                if t.estado == dominio.ESTADO_CERRADO:
                    resumen["cerrados"] += 1

        return {"total": len(tickets), "por_estado": por_estado,
                "promedio_horas_resolucion": promedio, "por_tecnico": por_tecnico}
