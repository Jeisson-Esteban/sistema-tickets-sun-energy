"""Pruebas de componente (caja negra) sobre cada endpoint de la API."""
from tests.conftest import registrar, login, h


# ---- RF-01 Registro e inicio de sesión ----
def test_cp01_registro_valido(client):
    r = registrar(client, "Ana", "ana@cliente.co")
    assert r.status_code == 201 and r.get_json()["rol"] == "cliente"


def test_cp02_registro_email_invalido(client):
    assert registrar(client, "Ana", "ana-sin-arroba").status_code == 400


def test_cp03_registro_email_duplicado(client):
    registrar(client, "Ana", "ana@cliente.co")
    assert registrar(client, "Ana 2", "ANA@cliente.co").status_code == 409


def test_cp04_password_corta(client):
    assert registrar(client, "Ana", "ana@cliente.co", password="123").status_code == 400


def test_cp05_login_valido_y_password_errada(client):
    registrar(client, "Ana", "ana@cliente.co")
    assert "token" in login(client, "ana@cliente.co")
    r = client.post("/auth/login", json={"email": "ana@cliente.co", "password": "otra"})
    assert r.status_code == 401


# ---- RF-02 Creación de tickets ----
def test_cp06_crear_ticket_valido(client, actores):
    r = client.post("/tickets", headers=h(actores["cli1"]["token"]),
                    json={"titulo": "Panel sin carga", "descripcion": "No carga la batería", "prioridad": "media"})
    assert r.status_code == 201 and r.get_json()["estado"] == "abierto"


def test_cp07_crear_ticket_sin_titulo(client, actores):
    r = client.post("/tickets", headers=h(actores["cli1"]["token"]), json={"titulo": " ", "descripcion": "x"})
    assert r.status_code == 400


def test_cp08_crear_ticket_sin_autenticacion(client):
    assert client.post("/tickets", json={"titulo": "a", "descripcion": "b"}).status_code == 401


def test_cp09_prioridad_invalida(client, actores):
    r = client.post("/tickets", headers=h(actores["cli1"]["token"]),
                    json={"titulo": "a", "descripcion": "b", "prioridad": "urgentisima"})
    assert r.status_code == 400


# ---- RF-03 Asignación ----
def test_cp10_admin_asigna_tecnico(client, actores, ticket):
    r = client.put(f"/tickets/{ticket}/asignar", headers=h(actores["admin"]["token"]),
                   json={"tecnico_id": actores["tec1"]["id"]})
    assert r.status_code == 200 and r.get_json()["estado"] == "asignado"


def test_cp11_cliente_no_puede_asignar(client, actores, ticket):
    r = client.put(f"/tickets/{ticket}/asignar", headers=h(actores["cli1"]["token"]),
                   json={"tecnico_id": actores["tec1"]["id"]})
    assert r.status_code == 403


def test_cp12_asignar_a_usuario_que_no_es_tecnico(client, actores, ticket):
    r = client.put(f"/tickets/{ticket}/asignar", headers=h(actores["admin"]["token"]),
                   json={"tecnico_id": actores["cli2"]["id"]})
    assert r.status_code == 400


# ---- Seguridad / control de acceso ----
def test_cp13_cliente_no_ve_ticket_ajeno(client, actores, ticket):
    r = client.get(f"/tickets/{ticket}", headers=h(actores["cli2"]["token"]))
    assert r.status_code == 403


def test_cp14_listado_solo_tickets_propios(client, actores, ticket):
    r = client.get("/tickets", headers=h(actores["cli2"]["token"]))
    assert r.get_json() == []


# ---- RF-04 Comentarios y estados ----
def test_cp15_comentario_vacio(client, actores, ticket):
    r = client.post(f"/tickets/{ticket}/comentarios", headers=h(actores["cli1"]["token"]), json={"texto": "  "})
    assert r.status_code == 400


def test_cp16_estado_invalido(client, actores, ticket):
    client.put(f"/tickets/{ticket}/asignar", headers=h(actores["admin"]["token"]),
               json={"tecnico_id": actores["tec1"]["id"]})
    r = client.patch(f"/tickets/{ticket}/estado", headers=h(actores["tec1"]["token"]), json={"estado": "pausado"})
    assert r.status_code == 400


def test_cp17_transicion_no_permitida(client, actores, ticket):
    """Un ticket asignado no puede pasar directo a resuelto."""
    client.put(f"/tickets/{ticket}/asignar", headers=h(actores["admin"]["token"]),
               json={"tecnico_id": actores["tec1"]["id"]})
    r = client.patch(f"/tickets/{ticket}/estado", headers=h(actores["tec1"]["token"]), json={"estado": "resuelto"})
    assert r.status_code == 409


def test_cp18_tecnico_no_asignado_no_cambia_estado(client, actores, ticket):
    client.put(f"/tickets/{ticket}/asignar", headers=h(actores["admin"]["token"]),
               json={"tecnico_id": actores["tec1"]["id"]})
    r = client.patch(f"/tickets/{ticket}/estado", headers=h(actores["tec2"]["token"]), json={"estado": "en_progreso"})
    assert r.status_code == 403


# ---- RF-06 Reportes ----
def test_cp19_metricas_sin_tickets_cerrados(client, actores, ticket):
    r = client.get("/reportes/metricas", headers=h(actores["admin"]["token"]))
    assert r.status_code == 200 and r.get_json()["promedio_horas_resolucion"] == 0.0


def test_cp20_metricas_solo_admin(client, actores):
    assert client.get("/reportes/metricas", headers=h(actores["cli1"]["token"])).status_code == 403


# ---- Casos agregados tras la revisión (seguridad de roles, soporte y notificaciones) ----
def test_cp21_registro_publico_como_admin(client):
    r = registrar(client, "Intruso", "intruso@correo.co", rol="admin")
    assert r.status_code == 403


def test_cp22_admin_crea_tecnico_y_este_inicia_sesion(client, actores):
    r = client.post("/usuarios", headers=h(actores["admin"]["token"]),
                    json={"nombre": "Carlos", "email": "carlos@sunenergy.co", "password": "Clave1234", "rol": "tecnico"})
    assert r.status_code == 201 and r.get_json()["rol"] == "tecnico"
    assert login(client, "carlos@sunenergy.co")["rol"] == "tecnico"


def test_cp23_tecnico_notificado_al_ser_asignado(client, actores, ticket):
    client.put(f"/tickets/{ticket}/asignar", headers=h(actores["admin"]["token"]), json={"tecnico_id": actores["tec1"]["id"]})
    notifs = client.get("/notificaciones", headers=h(actores["tec1"]["token"])).get_json()
    assert {n["canal"] for n in notifs if "asignó" in n["mensaje"]} == {"email", "app"}


def test_cp24_cliente_comenta_y_tecnico_es_notificado(client, actores, ticket):
    client.put(f"/tickets/{ticket}/asignar", headers=h(actores["admin"]["token"]), json={"tecnico_id": actores["tec1"]["id"]})
    client.post(f"/tickets/{ticket}/comentarios", headers=h(actores["cli1"]["token"]), json={"texto": "Adjunto foto del inversor"})
    notifs = client.get("/notificaciones", headers=h(actores["tec1"]["token"])).get_json()
    assert any("comentario" in n["mensaje"] for n in notifs)


def test_cp25_cliente_ajeno_no_puede_comentar(client, actores, ticket):
    r = client.post(f"/tickets/{ticket}/comentarios", headers=h(actores["cli2"]["token"]), json={"texto": "hola"})
    assert r.status_code == 403


# ---- Casos agregados tras la prueba de mutación (mutantes sobrevivientes M01, M03, M08, M09) ----
def test_cp26_password_en_valor_limite(client):
    """Valor límite: 7 caracteres se rechaza y 8 se acepta."""
    assert registrar(client, "Ana", "ana@cliente.co", password="Clave12").status_code == 400
    assert registrar(client, "Ana", "ana@cliente.co", password="Clave123").status_code == 201


def test_cp27_tecnico_no_puede_crear_tickets(client, actores):
    r = client.post("/tickets", headers=h(actores["tec1"]["token"]), json={"titulo": "a", "descripcion": "b"})
    assert r.status_code == 403


def test_cp28_cliente_ajeno_no_puede_cerrar(client, actores, ticket):
    client.put(f"/tickets/{ticket}/asignar", headers=h(actores["admin"]["token"]), json={"tecnico_id": actores["tec1"]["id"]})
    for e in ("en_progreso", "resuelto"):
        client.patch(f"/tickets/{ticket}/estado", headers=h(actores["tec1"]["token"]), json={"estado": e})
    r = client.patch(f"/tickets/{ticket}/estado", headers=h(actores["cli2"]["token"]), json={"estado": "cerrado"})
    assert r.status_code == 403


def test_cp29_metricas_por_tecnico_sin_cerrar(client, actores, ticket):
    client.put(f"/tickets/{ticket}/asignar", headers=h(actores["admin"]["token"]), json={"tecnico_id": actores["tec1"]["id"]})
    m = client.get("/reportes/metricas", headers=h(actores["admin"]["token"])).get_json()
    assert m["por_tecnico"][str(actores["tec1"]["id"])] == {"asignados": 1, "cerrados": 0}
