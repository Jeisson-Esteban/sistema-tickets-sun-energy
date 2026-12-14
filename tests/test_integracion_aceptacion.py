"""Pruebas de integración (flujo entre módulos) y de aceptación (criterios Dado/Cuando/Entonces)."""
from tests.conftest import h


def _ciclo_completo(client, a, ticket):
    adm, tec, cli = h(a["admin"]["token"]), h(a["tec1"]["token"]), h(a["cli1"]["token"])
    assert client.put(f"/tickets/{ticket}/asignar", headers=adm, json={"tecnico_id": a["tec1"]["id"]}).status_code == 200
    assert client.patch(f"/tickets/{ticket}/estado", headers=tec, json={"estado": "en_progreso"}).status_code == 200
    assert client.post(f"/tickets/{ticket}/comentarios", headers=tec, json={"texto": "Se revisa el inversor en sitio"}).status_code == 201
    assert client.patch(f"/tickets/{ticket}/estado", headers=tec, json={"estado": "resuelto"}).status_code == 200
    assert client.patch(f"/tickets/{ticket}/estado", headers=cli, json={"estado": "cerrado"}).status_code == 200


# ---------------- Integración ----------------
def test_ci01_flujo_tickets_comentarios_notificaciones(client, actores, ticket):
    """Integra tickets + asignación + estados + comentarios + notificaciones."""
    _ciclo_completo(client, actores, ticket)
    detalle = client.get(f"/tickets/{ticket}", headers=h(actores["cli1"]["token"])).get_json()
    assert detalle["ticket"]["estado"] == "cerrado" and len(detalle["comentarios"]) == 1
    notifs = client.get("/notificaciones", headers=h(actores["cli1"]["token"])).get_json()
    mensajes = [n["mensaje"] for n in notifs]
    assert any("comentario" in m for m in mensajes), "El cliente debe ser notificado del comentario del técnico"
    assert {n["canal"] for n in notifs} == {"email", "app"}


def test_ci02_tickets_y_reportes(client, actores, ticket):
    """Integra el módulo de tickets con el de reportes y métricas."""
    _ciclo_completo(client, actores, ticket)
    m = client.get("/reportes/metricas", headers=h(actores["admin"]["token"])).get_json()
    assert m["total"] == 1 and m["por_estado"]["cerrado"] == 1
    assert m["por_tecnico"][str(actores["tec1"]["id"])] == {"asignados": 1, "cerrados": 1}


def test_ci03_ticket_cerrado_no_se_reabre(client, actores, ticket):
    _ciclo_completo(client, actores, ticket)
    r = client.patch(f"/tickets/{ticket}/estado", headers=h(actores["tec1"]["token"]), json={"estado": "en_progreso"})
    assert r.status_code == 409


# ---------------- Aceptación ----------------
def test_ca01_cliente_reporta_y_sigue_su_solicitud(client, actores):
    """HU-01. Dado un cliente autenticado, cuando crea un ticket, entonces lo ve en su listado con estado 'abierto'."""
    cli = h(actores["cli1"]["token"])
    client.post("/tickets", headers=cli, json={"titulo": "Batería descargada", "descripcion": "Dura 2 horas", "prioridad": "media"})
    lista = client.get("/tickets", headers=cli).get_json()
    assert len(lista) == 1 and lista[0]["estado"] == "abierto"


def test_ca02_tecnico_solo_ve_sus_asignaciones(client, actores, ticket):
    """HU-02. Dado un ticket asignado a tec1, cuando tec2 consulta su bandeja, entonces no lo ve."""
    client.put(f"/tickets/{ticket}/asignar", headers=h(actores["admin"]["token"]), json={"tecnico_id": actores["tec1"]["id"]})
    assert len(client.get("/tickets", headers=h(actores["tec1"]["token"])).get_json()) == 1
    assert client.get("/tickets", headers=h(actores["tec2"]["token"])).get_json() == []


def test_ca03_cliente_es_notificado_de_cada_cambio(client, actores, ticket):
    """HU-03. Dado un ticket en atención, cuando cambia de estado, entonces el cliente recibe aviso por correo y en la app."""
    client.put(f"/tickets/{ticket}/asignar", headers=h(actores["admin"]["token"]), json={"tecnico_id": actores["tec1"]["id"]})
    client.patch(f"/tickets/{ticket}/estado", headers=h(actores["tec1"]["token"]), json={"estado": "en_progreso"})
    notifs = client.get("/notificaciones", headers=h(actores["cli1"]["token"])).get_json()
    assert sum(1 for n in notifs if "en_progreso" in n["mensaje"]) == 2


def test_ca04_admin_consulta_rendimiento(client, actores, ticket):
    """HU-04. Dado un ticket cerrado, cuando el administrador consulta métricas, entonces ve el promedio de resolución."""
    _ciclo_completo(client, actores, ticket)
    m = client.get("/reportes/metricas", headers=h(actores["admin"]["token"])).get_json()
    assert m["promedio_horas_resolucion"] >= 0 and m["por_estado"]["cerrado"] == 1
