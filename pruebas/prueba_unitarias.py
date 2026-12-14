"""Pruebas de componente (caja negra) sobre cada endpoint de la API."""
from pruebas.utilidades import cabecera, ingresar, iniciar_sesion, registrar


def _asignar(cliente_http, actores, ticket, tecnico="tec1"):
    return cliente_http.put(f"/tickets/{ticket}/asignar", headers=cabecera(actores["administrador"]["token"]),
                            json={"tecnico_id": actores[tecnico]["id"]})


# ---- RF-01 Registro e inicio de sesión ----
def prueba_cp01_registro_valido(cliente_http):
    respuesta = registrar(cliente_http, "Ana", "ana@cliente.co")
    assert respuesta.status_code == 201 and respuesta.get_json()["rol"] == "cliente"


def prueba_cp02_registro_correo_invalido(cliente_http):
    assert registrar(cliente_http, "Ana", "ana-sin-arroba").status_code == 400


def prueba_cp03_registro_correo_duplicado(cliente_http):
    registrar(cliente_http, "Ana", "ana@cliente.co")
    assert registrar(cliente_http, "Ana 2", "ANA@cliente.co").status_code == 409


def prueba_cp04_contrasena_corta(cliente_http):
    assert registrar(cliente_http, "Ana", "ana@cliente.co", contrasena="123").status_code == 400


def prueba_cp05_ingreso_valido_y_contrasena_errada(cliente_http):
    registrar(cliente_http, "Ana", "ana@cliente.co")
    assert "token" in iniciar_sesion(cliente_http, "ana@cliente.co")
    assert ingresar(cliente_http, "ana@cliente.co", "otra").status_code == 401


# ---- RF-02 Creación de tickets ----
def prueba_cp06_crear_ticket_valido(cliente_http, actores):
    respuesta = cliente_http.post("/tickets", headers=cabecera(actores["cli1"]["token"]),
                                  json={"titulo": "Panel sin carga", "descripcion": "No carga la batería",
                                        "prioridad": "media"})
    assert respuesta.status_code == 201 and respuesta.get_json()["estado"] == "abierto"


def prueba_cp07_crear_ticket_sin_titulo(cliente_http, actores):
    respuesta = cliente_http.post("/tickets", headers=cabecera(actores["cli1"]["token"]),
                                  json={"titulo": " ", "descripcion": "x"})
    assert respuesta.status_code == 400


def prueba_cp08_crear_ticket_sin_autenticacion(cliente_http):
    assert cliente_http.post("/tickets", json={"titulo": "a", "descripcion": "b"}).status_code == 401


def prueba_cp09_prioridad_invalida(cliente_http, actores):
    respuesta = cliente_http.post("/tickets", headers=cabecera(actores["cli1"]["token"]),
                                  json={"titulo": "a", "descripcion": "b", "prioridad": "urgentisima"})
    assert respuesta.status_code == 400


# ---- RF-03 Asignación ----
def prueba_cp10_administrador_asigna_tecnico(cliente_http, actores, ticket):
    respuesta = _asignar(cliente_http, actores, ticket)
    assert respuesta.status_code == 200 and respuesta.get_json()["estado"] == "asignado"


def prueba_cp11_cliente_no_puede_asignar(cliente_http, actores, ticket):
    respuesta = cliente_http.put(f"/tickets/{ticket}/asignar", headers=cabecera(actores["cli1"]["token"]),
                                 json={"tecnico_id": actores["tec1"]["id"]})
    assert respuesta.status_code == 403


def prueba_cp12_asignar_a_usuario_que_no_es_tecnico(cliente_http, actores, ticket):
    respuesta = cliente_http.put(f"/tickets/{ticket}/asignar", headers=cabecera(actores["administrador"]["token"]),
                                 json={"tecnico_id": actores["cli2"]["id"]})
    assert respuesta.status_code == 400


# ---- Seguridad / control de acceso ----
def prueba_cp13_cliente_no_ve_ticket_ajeno(cliente_http, actores, ticket):
    respuesta = cliente_http.get(f"/tickets/{ticket}", headers=cabecera(actores["cli2"]["token"]))
    assert respuesta.status_code == 403


def prueba_cp14_listado_solo_tickets_propios(cliente_http, actores, ticket):
    respuesta = cliente_http.get("/tickets", headers=cabecera(actores["cli2"]["token"]))
    assert respuesta.get_json() == []


# ---- RF-04 Comentarios y estados ----
def prueba_cp15_comentario_vacio(cliente_http, actores, ticket):
    respuesta = cliente_http.post(f"/tickets/{ticket}/comentarios", headers=cabecera(actores["cli1"]["token"]),
                                  json={"texto": "  "})
    assert respuesta.status_code == 400


def prueba_cp16_estado_invalido(cliente_http, actores, ticket):
    _asignar(cliente_http, actores, ticket)
    respuesta = cliente_http.patch(f"/tickets/{ticket}/estado", headers=cabecera(actores["tec1"]["token"]),
                                   json={"estado": "pausado"})
    assert respuesta.status_code == 400


def prueba_cp17_transicion_no_permitida(cliente_http, actores, ticket):
    """Un ticket asignado no puede pasar directo a resuelto."""
    _asignar(cliente_http, actores, ticket)
    respuesta = cliente_http.patch(f"/tickets/{ticket}/estado", headers=cabecera(actores["tec1"]["token"]),
                                   json={"estado": "resuelto"})
    assert respuesta.status_code == 409


def prueba_cp18_tecnico_no_asignado_no_cambia_estado(cliente_http, actores, ticket):
    _asignar(cliente_http, actores, ticket)
    respuesta = cliente_http.patch(f"/tickets/{ticket}/estado", headers=cabecera(actores["tec2"]["token"]),
                                   json={"estado": "en_progreso"})
    assert respuesta.status_code == 403


# ---- RF-06 Reportes ----
def prueba_cp19_metricas_sin_tickets_cerrados(cliente_http, actores, ticket):
    respuesta = cliente_http.get("/reportes/metricas", headers=cabecera(actores["administrador"]["token"]))
    assert respuesta.status_code == 200 and respuesta.get_json()["promedio_horas_resolucion"] == 0.0


def prueba_cp20_metricas_solo_administrador(cliente_http, actores):
    respuesta = cliente_http.get("/reportes/metricas", headers=cabecera(actores["cli1"]["token"]))
    assert respuesta.status_code == 403


# ---- Casos agregados tras la revisión (seguridad de roles, soporte y notificaciones) ----
def prueba_cp21_registro_publico_como_administrador(cliente_http):
    respuesta = registrar(cliente_http, "Intruso", "intruso@correo.co", rol="administrador")
    assert respuesta.status_code == 403


def prueba_cp22_administrador_crea_tecnico_y_este_inicia_sesion(cliente_http, actores):
    respuesta = cliente_http.post("/usuarios", headers=cabecera(actores["administrador"]["token"]),
                                  json={"nombre": "Carlos", "correo": "carlos@sunenergy.co",
                                        "contrasena": "Clave1234", "rol": "tecnico"})
    assert respuesta.status_code == 201 and respuesta.get_json()["rol"] == "tecnico"
    assert iniciar_sesion(cliente_http, "carlos@sunenergy.co")["rol"] == "tecnico"


def prueba_cp23_tecnico_notificado_al_ser_asignado(cliente_http, actores, ticket):
    _asignar(cliente_http, actores, ticket)
    notificaciones = cliente_http.get("/notificaciones", headers=cabecera(actores["tec1"]["token"])).get_json()
    assert {n["canal"] for n in notificaciones if "asignó" in n["mensaje"]} == {"correo", "aplicacion"}


def prueba_cp24_cliente_comenta_y_tecnico_es_notificado(cliente_http, actores, ticket):
    _asignar(cliente_http, actores, ticket)
    cliente_http.post(f"/tickets/{ticket}/comentarios", headers=cabecera(actores["cli1"]["token"]),
                      json={"texto": "Adjunto foto del inversor"})
    notificaciones = cliente_http.get("/notificaciones", headers=cabecera(actores["tec1"]["token"])).get_json()
    assert any("comentario" in n["mensaje"] for n in notificaciones)


def prueba_cp25_cliente_ajeno_no_puede_comentar(cliente_http, actores, ticket):
    respuesta = cliente_http.post(f"/tickets/{ticket}/comentarios", headers=cabecera(actores["cli2"]["token"]),
                                  json={"texto": "hola"})
    assert respuesta.status_code == 403


# ---- Casos agregados tras la prueba de mutación (mutantes sobrevivientes M01, M03, M08, M09) ----
def prueba_cp26_contrasena_en_valor_limite(cliente_http):
    """Valor límite: 7 caracteres se rechaza y 8 se acepta."""
    assert registrar(cliente_http, "Ana", "ana@cliente.co", contrasena="Clave12").status_code == 400
    assert registrar(cliente_http, "Ana", "ana@cliente.co", contrasena="Clave123").status_code == 201


def prueba_cp27_tecnico_no_puede_crear_tickets(cliente_http, actores):
    respuesta = cliente_http.post("/tickets", headers=cabecera(actores["tec1"]["token"]),
                                  json={"titulo": "a", "descripcion": "b"})
    assert respuesta.status_code == 403


def prueba_cp28_cliente_ajeno_no_puede_cerrar(cliente_http, actores, ticket):
    _asignar(cliente_http, actores, ticket)
    for estado in ("en_progreso", "resuelto"):
        cliente_http.patch(f"/tickets/{ticket}/estado", headers=cabecera(actores["tec1"]["token"]),
                           json={"estado": estado})
    respuesta = cliente_http.patch(f"/tickets/{ticket}/estado", headers=cabecera(actores["cli2"]["token"]),
                                   json={"estado": "cerrado"})
    assert respuesta.status_code == 403


def prueba_cp29_metricas_por_tecnico_sin_cerrar(cliente_http, actores, ticket):
    _asignar(cliente_http, actores, ticket)
    metricas = cliente_http.get("/reportes/metricas", headers=cabecera(actores["administrador"]["token"])).get_json()
    assert metricas["por_tecnico"][str(actores["tec1"]["id"])] == {"asignados": 1, "cerrados": 0}
