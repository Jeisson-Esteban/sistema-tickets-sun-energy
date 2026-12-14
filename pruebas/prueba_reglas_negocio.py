"""Pruebas de reglas de negocio y casos borde a través de la API (CN01–CN24)."""
import pytest

from aplicacion import crear_aplicacion
from pruebas.conftest import configuracion_prueba
from pruebas.utilidades import ADMINISTRADOR, cabecera, ingresar, iniciar_sesion, registrar


def _asignar(cliente_http, actores, ticket, tecnico="tec1"):
    return cliente_http.put(f"/tickets/{ticket}/asignar", headers=cabecera(actores["administrador"]["token"]),
                            json={"tecnico_id": actores[tecnico]["id"]})


def _estado(cliente_http, actores, ticket, estado, quien="tec1"):
    return cliente_http.patch(f"/tickets/{ticket}/estado", headers=cabecera(actores[quien]["token"]),
                              json={"estado": estado})


def _notificaciones(cliente_http, actores, quien):
    return cliente_http.get("/notificaciones", headers=cabecera(actores[quien]["token"])).get_json()


# ---------------- Ticket inexistente ----------------
@pytest.mark.parametrize("metodo, sufijo, cuerpo", [
    ("get", "", None), ("put", "/asignar", {"tecnico_id": 2}),
    ("patch", "/estado", {"estado": "cerrado"}), ("post", "/comentarios", {"texto": "hola"})])
def prueba_cn01_ticket_inexistente_responde_404(cliente_http, actores, metodo, sufijo, cuerpo):
    respuesta = getattr(cliente_http, metodo)(f"/tickets/9999{sufijo}",
                                              headers=cabecera(actores["administrador"]["token"]), json=cuerpo)
    assert respuesta.status_code == 404 and respuesta.get_json()["error"] == "Ticket no encontrado"


@pytest.mark.parametrize("metodo, ruta", [
    ("post", "/usuarios"), ("get", "/tickets"), ("get", "/tickets/1"), ("put", "/tickets/1/asignar"),
    ("patch", "/tickets/1/estado"), ("post", "/tickets/1/comentarios"), ("get", "/notificaciones"),
    ("get", "/reportes/metricas"), ("post", "/autenticacion/salida")])
def prueba_cn02_todas_las_rutas_protegidas_exigen_sesion(cliente_http, metodo, ruta):
    assert getattr(cliente_http, metodo)(ruta, json={}).status_code == 401


# ---------------- Creación ----------------
def prueba_cn03_prioridad_por_defecto_y_datos_guardados(cliente_http, actores):
    token = actores["cli1"]["token"]
    ticket_id = cliente_http.post("/tickets", headers=cabecera(token),
                                  json={"titulo": "  Falla  ", "descripcion": " Sin energía "}).get_json()["id"]
    ticket = cliente_http.get(f"/tickets/{ticket_id}", headers=cabecera(token)).get_json()["ticket"]
    assert ticket["prioridad"] == "media" and ticket["titulo"] == "Falla" and ticket["descripcion"] == "Sin energía"
    assert ticket["cliente_id"] == actores["cli1"]["id"] and ticket["tecnico_id"] is None
    assert ticket["cerrado_en"] is None and ticket["creado_en"]


@pytest.mark.parametrize("prioridad", ["baja", "media", "alta", "critica"])
def prueba_cn04_todas_las_prioridades_validas(cliente_http, actores, prioridad):
    respuesta = cliente_http.post("/tickets", headers=cabecera(actores["cli1"]["token"]),
                                  json={"titulo": "a", "descripcion": "b", "prioridad": prioridad})
    assert respuesta.status_code == 201


def prueba_cn05_administrador_no_crea_tickets(cliente_http, actores):
    respuesta = cliente_http.post("/tickets", headers=cabecera(actores["administrador"]["token"]),
                                  json={"titulo": "a", "descripcion": "b"})
    assert respuesta.status_code == 403


# ---------------- Asignación ----------------
def prueba_cn06_reasignar_un_ticket_asignado(cliente_http, actores, ticket):
    _asignar(cliente_http, actores, ticket)
    respuesta = _asignar(cliente_http, actores, ticket, "tec2")
    assert respuesta.status_code == 200 and respuesta.get_json()["tecnico_id"] == actores["tec2"]["id"]
    assert cliente_http.get("/tickets", headers=cabecera(actores["tec1"]["token"])).get_json() == []


def prueba_cn07_no_se_asigna_ticket_en_progreso(cliente_http, actores, ticket):
    _asignar(cliente_http, actores, ticket)
    _estado(cliente_http, actores, ticket, "en_progreso")
    assert _asignar(cliente_http, actores, ticket, "tec2").status_code == 409


@pytest.mark.parametrize("tecnico_id", [None, True, "2", 0, -1, 2.0, 9999])
def prueba_cn08_tecnico_id_invalido(cliente_http, actores, ticket, tecnico_id):
    respuesta = cliente_http.put(f"/tickets/{ticket}/asignar", headers=cabecera(actores["administrador"]["token"]),
                                 json={"tecnico_id": tecnico_id})
    assert respuesta.status_code == 400


def prueba_cn09_asignar_a_otro_administrador_falla(cliente_http, actores, ticket):
    respuesta = cliente_http.put(f"/tickets/{ticket}/asignar", headers=cabecera(actores["administrador"]["token"]),
                                 json={"tecnico_id": actores["administrador"]["id"]})
    assert respuesta.status_code == 400


def prueba_cn10_asignacion_fallida_no_deja_rastros(cliente_http, actores, ticket):
    _asignar(cliente_http, actores, ticket)
    _estado(cliente_http, actores, ticket, "en_progreso")
    antes = len(_notificaciones(cliente_http, actores, "tec2"))
    _asignar(cliente_http, actores, ticket, "tec2")  # 409
    assert len(_notificaciones(cliente_http, actores, "tec2")) == antes
    detalle = cliente_http.get(f"/tickets/{ticket}", headers=cabecera(actores["administrador"]["token"])).get_json()
    assert detalle["ticket"]["tecnico_id"] == actores["tec1"]["id"]


# ---------------- Estados ----------------
def prueba_cn11_reabrir_desde_resuelto(cliente_http, actores, ticket):
    _asignar(cliente_http, actores, ticket)
    for estado in ("en_progreso", "resuelto", "en_progreso"):
        assert _estado(cliente_http, actores, ticket, estado).status_code == 200


def prueba_cn12_administrador_puede_cerrar_y_queda_fecha(cliente_http, actores, ticket):
    _asignar(cliente_http, actores, ticket)
    _estado(cliente_http, actores, ticket, "en_progreso")
    _estado(cliente_http, actores, ticket, "resuelto")
    assert _estado(cliente_http, actores, ticket, "cerrado", "administrador").status_code == 200
    detalle = cliente_http.get(f"/tickets/{ticket}", headers=cabecera(actores["cli1"]["token"])).get_json()
    assert detalle["ticket"]["cerrado_en"] >= detalle["ticket"]["creado_en"]


def prueba_cn13_tecnico_no_puede_cerrar(cliente_http, actores, ticket):
    _asignar(cliente_http, actores, ticket)
    _estado(cliente_http, actores, ticket, "en_progreso")
    _estado(cliente_http, actores, ticket, "resuelto")
    assert _estado(cliente_http, actores, ticket, "cerrado").status_code == 403


def prueba_cn14_no_se_cierra_sin_resolver(cliente_http, actores, ticket):
    assert _estado(cliente_http, actores, ticket, "cerrado", "cli1").status_code == 409


def prueba_cn15_cambio_rechazado_no_notifica(cliente_http, actores, ticket):
    _asignar(cliente_http, actores, ticket)
    antes = len(_notificaciones(cliente_http, actores, "cli1"))
    _estado(cliente_http, actores, ticket, "resuelto")  # 409
    _estado(cliente_http, actores, ticket, "en_progreso", "tec2")  # 403
    assert len(_notificaciones(cliente_http, actores, "cli1")) == antes


# ---------------- Comentarios y notificaciones ----------------
def prueba_cn16_comentario_sin_tecnico_no_genera_aviso(cliente_http, actores, ticket):
    respuesta = cliente_http.post(f"/tickets/{ticket}/comentarios", headers=cabecera(actores["cli1"]["token"]),
                                  json={"texto": "¿Alguna novedad?"})
    assert respuesta.status_code == 201
    assert not any("comentario" in n["mensaje"] for n in _notificaciones(cliente_http, actores, "cli1"))


def prueba_cn17_comentario_del_administrador_notifica_al_cliente(cliente_http, actores, ticket):
    cliente_http.post(f"/tickets/{ticket}/comentarios", headers=cabecera(actores["administrador"]["token"]),
                      json={"texto": "Lo revisamos hoy"})
    mensajes = [n["mensaje"] for n in _notificaciones(cliente_http, actores, "cli1")]
    assert mensajes.count(f"Nuevo comentario en el ticket #{ticket}") == 2


def prueba_cn18_tecnico_no_asignado_no_comenta(cliente_http, actores, ticket):
    _asignar(cliente_http, actores, ticket)
    respuesta = cliente_http.post(f"/tickets/{ticket}/comentarios", headers=cabecera(actores["tec2"]["token"]),
                                  json={"texto": "hola"})
    assert respuesta.status_code == 403


def prueba_cn19_notificaciones_son_privadas(cliente_http, actores, ticket):
    _asignar(cliente_http, actores, ticket)
    assert _notificaciones(cliente_http, actores, "cli2") == []
    assert _notificaciones(cliente_http, actores, "tec2") == []
    assert all(n["ticket_id"] == ticket for n in _notificaciones(cliente_http, actores, "tec1"))


def prueba_cn20_comentarios_en_orden_y_con_autor(cliente_http, actores, ticket):
    _asignar(cliente_http, actores, ticket)
    for quien, texto in (("cli1", "uno"), ("tec1", "dos"), ("cli1", "tres")):
        cliente_http.post(f"/tickets/{ticket}/comentarios", headers=cabecera(actores[quien]["token"]),
                          json={"texto": texto})
    comentarios = cliente_http.get(f"/tickets/{ticket}",
                                   headers=cabecera(actores["tec1"]["token"])).get_json()["comentarios"]
    assert [c["texto"] for c in comentarios] == ["uno", "dos", "tres"]
    assert [c["autor_id"] for c in comentarios] == [actores["cli1"]["id"], actores["tec1"]["id"],
                                                     actores["cli1"]["id"]]


# ---------------- Reportes ----------------
def prueba_cn21_metricas_cuentan_por_estado(cliente_http, actores, ticket):
    cliente_http.post("/tickets", headers=cabecera(actores["cli2"]["token"]), json={"titulo": "a", "descripcion": "b"})
    _asignar(cliente_http, actores, ticket)
    metricas = cliente_http.get("/reportes/metricas", headers=cabecera(actores["administrador"]["token"])).get_json()
    assert metricas["total"] == 2
    assert metricas["por_estado"] == {"abierto": 1, "asignado": 1, "en_progreso": 0, "resuelto": 0, "cerrado": 0}


def prueba_cn22_administrador_ve_todos_los_tickets(cliente_http, actores, ticket):
    cliente_http.post("/tickets", headers=cabecera(actores["cli2"]["token"]), json={"titulo": "a", "descripcion": "b"})
    lista = cliente_http.get("/tickets", headers=cabecera(actores["administrador"]["token"])).get_json()
    assert len(lista) == 2 and {t["cliente_id"] for t in lista} == {actores["cli1"]["id"], actores["cli2"]["id"]}


# ---------------- Sesiones ----------------
def prueba_cn23_nuevo_ingreso_invalida_la_sesion_anterior(cliente_http):
    primero = iniciar_sesion(cliente_http, *ADMINISTRADOR)["token"]
    segundo = iniciar_sesion(cliente_http, *ADMINISTRADOR)["token"]
    assert primero != segundo
    assert cliente_http.get("/tickets", headers=cabecera(primero)).status_code == 401
    assert cliente_http.get("/tickets", headers=cabecera(segundo)).status_code == 200


def prueba_cn24_ingreso_ignora_mayusculas_del_correo(cliente_http):
    registrar(cliente_http, "Ana", "ana@cliente.co")
    assert ingresar(cliente_http, "  ANA@Cliente.co ").status_code == 200


def prueba_cn25_correo_inexistente_y_contrasena_errada_responden_igual(cliente_http):
    no_existe = ingresar(cliente_http, "nadie@x.co", "Clave1234")
    errada = ingresar(cliente_http, ADMINISTRADOR[0], "Clave1234")
    assert no_existe.status_code == errada.status_code == 401
    assert no_existe.get_json() == errada.get_json()


def prueba_cn26_bloqueo_es_por_correo(cliente_http):
    registrar(cliente_http, "Ana", "ana@cliente.co")
    for _ in range(5):
        ingresar(cliente_http, ADMINISTRADOR[0], "Mala12345")
    assert ingresar(cliente_http, "ana@cliente.co").status_code == 200


def prueba_cn27_ingreso_exitoso_reinicia_el_conteo(cliente_http):
    for _ in range(4):
        ingresar(cliente_http, ADMINISTRADOR[0], "Mala12345")
    assert ingresar(cliente_http, *ADMINISTRADOR).status_code == 200
    for _ in range(4):
        ingresar(cliente_http, ADMINISTRADOR[0], "Mala12345")
    assert ingresar(cliente_http, *ADMINISTRADOR).status_code == 200


def prueba_cn28_administrador_inicial_no_se_duplica(tmp_path):
    ruta = str(tmp_path / "tickets.db")
    for _ in range(2):
        aplicacion = crear_aplicacion(configuracion_prueba(ruta_base_datos=ruta))
        with aplicacion.extensions["base_datos"].transaccion() as repos:
            total = repos.conexion.execute("SELECT COUNT(*) FROM usuarios WHERE rol='administrador'").fetchone()[0]
        aplicacion.extensions["base_datos"].cerrar()
        assert total == 1


def prueba_cn29_solicitud_sin_cuerpo(cliente_http, actores):
    assert cliente_http.post("/tickets", headers=cabecera(actores["cli1"]["token"])).status_code == 400
    assert cliente_http.post("/autenticacion/ingreso").status_code == 401


def prueba_cn30_correo_duplicado_en_carrera_responde_409(cliente_http, monkeypatch):
    """Si dos registros simultáneos pasan la verificación, la restricción UNIQUE responde 409 y no 500."""
    from aplicacion.repositorios import RepositorioUsuarios
    registrar(cliente_http, "Ana", "ana@cliente.co")
    monkeypatch.setattr(RepositorioUsuarios, "existe_correo", lambda self, correo: False)
    assert registrar(cliente_http, "Ana", "ana@cliente.co").status_code == 409


@pytest.mark.parametrize("quien", ["tec1", "cli1"])
def prueba_cn31_solo_el_administrador_asigna(cliente_http, actores, ticket, quien):
    """Agregada tras la mutación v2 (sobrevivía M12: técnico puede asignar tickets)."""
    respuesta = cliente_http.put(f"/tickets/{ticket}/asignar", headers=cabecera(actores[quien]["token"]),
                                 json={"tecnico_id": actores["tec1"]["id"]})
    assert respuesta.status_code == 403
