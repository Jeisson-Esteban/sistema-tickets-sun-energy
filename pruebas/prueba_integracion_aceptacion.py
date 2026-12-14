"""Pruebas de integración (flujo entre módulos) y de aceptación (criterios Dado/Cuando/Entonces)."""
from pruebas.utilidades import cabecera


def _ciclo_completo(cliente_http, actores, ticket):
    administrador = cabecera(actores["administrador"]["token"])
    tecnico, cliente = cabecera(actores["tec1"]["token"]), cabecera(actores["cli1"]["token"])
    assert cliente_http.put(f"/tickets/{ticket}/asignar", headers=administrador,
                            json={"tecnico_id": actores["tec1"]["id"]}).status_code == 200
    assert cliente_http.patch(f"/tickets/{ticket}/estado", headers=tecnico,
                              json={"estado": "en_progreso"}).status_code == 200
    assert cliente_http.post(f"/tickets/{ticket}/comentarios", headers=tecnico,
                             json={"texto": "Se revisa el inversor en sitio"}).status_code == 201
    assert cliente_http.patch(f"/tickets/{ticket}/estado", headers=tecnico,
                              json={"estado": "resuelto"}).status_code == 200
    assert cliente_http.patch(f"/tickets/{ticket}/estado", headers=cliente,
                              json={"estado": "cerrado"}).status_code == 200


# ---------------- Integración ----------------
def prueba_ci01_flujo_tickets_comentarios_notificaciones(cliente_http, actores, ticket):
    """Integra tickets + asignación + estados + comentarios + notificaciones."""
    _ciclo_completo(cliente_http, actores, ticket)
    detalle = cliente_http.get(f"/tickets/{ticket}", headers=cabecera(actores["cli1"]["token"])).get_json()
    assert detalle["ticket"]["estado"] == "cerrado" and len(detalle["comentarios"]) == 1
    notificaciones = cliente_http.get("/notificaciones", headers=cabecera(actores["cli1"]["token"])).get_json()
    mensajes = [n["mensaje"] for n in notificaciones]
    assert any("comentario" in m for m in mensajes), "El cliente debe ser notificado del comentario del técnico"
    assert {n["canal"] for n in notificaciones} == {"correo", "aplicacion"}


def prueba_ci02_tickets_y_reportes(cliente_http, actores, ticket):
    """Integra el módulo de tickets con el de reportes y métricas."""
    _ciclo_completo(cliente_http, actores, ticket)
    metricas = cliente_http.get("/reportes/metricas", headers=cabecera(actores["administrador"]["token"])).get_json()
    assert metricas["total"] == 1 and metricas["por_estado"]["cerrado"] == 1
    assert metricas["por_tecnico"][str(actores["tec1"]["id"])] == {"asignados": 1, "cerrados": 1}


def prueba_ci03_ticket_cerrado_no_se_reabre(cliente_http, actores, ticket):
    _ciclo_completo(cliente_http, actores, ticket)
    respuesta = cliente_http.patch(f"/tickets/{ticket}/estado", headers=cabecera(actores["tec1"]["token"]),
                                   json={"estado": "en_progreso"})
    assert respuesta.status_code == 409


# ---------------- Aceptación ----------------
def prueba_ca01_cliente_reporta_y_sigue_su_solicitud(cliente_http, actores):
    """HU-01. Dado un cliente autenticado, cuando crea un ticket, entonces lo ve en su listado con estado 'abierto'."""
    cliente = cabecera(actores["cli1"]["token"])
    cliente_http.post("/tickets", headers=cliente,
                      json={"titulo": "Batería descargada", "descripcion": "Dura 2 horas", "prioridad": "media"})
    lista = cliente_http.get("/tickets", headers=cliente).get_json()
    assert len(lista) == 1 and lista[0]["estado"] == "abierto"


def prueba_ca02_tecnico_solo_ve_sus_asignaciones(cliente_http, actores, ticket):
    """HU-02. Dado un ticket asignado a tec1, cuando tec2 consulta su bandeja, entonces no lo ve."""
    cliente_http.put(f"/tickets/{ticket}/asignar", headers=cabecera(actores["administrador"]["token"]),
                     json={"tecnico_id": actores["tec1"]["id"]})
    assert len(cliente_http.get("/tickets", headers=cabecera(actores["tec1"]["token"])).get_json()) == 1
    assert cliente_http.get("/tickets", headers=cabecera(actores["tec2"]["token"])).get_json() == []


def prueba_ca03_cliente_es_notificado_de_cada_cambio(cliente_http, actores, ticket):
    """HU-03. Dado un ticket en atención, cuando cambia de estado, entonces el cliente recibe aviso por correo y en la aplicación."""
    cliente_http.put(f"/tickets/{ticket}/asignar", headers=cabecera(actores["administrador"]["token"]),
                     json={"tecnico_id": actores["tec1"]["id"]})
    cliente_http.patch(f"/tickets/{ticket}/estado", headers=cabecera(actores["tec1"]["token"]),
                       json={"estado": "en_progreso"})
    notificaciones = cliente_http.get("/notificaciones", headers=cabecera(actores["cli1"]["token"])).get_json()
    assert sum(1 for n in notificaciones if "en_progreso" in n["mensaje"]) == 2


def prueba_ca04_administrador_consulta_rendimiento(cliente_http, actores, ticket):
    """HU-04. Dado un ticket cerrado, cuando el administrador consulta métricas, entonces ve el promedio de resolución."""
    _ciclo_completo(cliente_http, actores, ticket)
    metricas = cliente_http.get("/reportes/metricas", headers=cabecera(actores["administrador"]["token"])).get_json()
    assert metricas["promedio_horas_resolucion"] >= 0 and metricas["por_estado"]["cerrado"] == 1
