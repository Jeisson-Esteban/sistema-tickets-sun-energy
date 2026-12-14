"""Pruebas unitarias de las piezas internas (sin HTTP): dominio, validaciones, seguridad,
configuración y base de datos."""
import threading

import pytest

from aplicacion import dominio, validaciones
from aplicacion.base_datos import BaseDatos
from aplicacion.configuracion import Configuracion
from aplicacion.dominio import Ticket, Usuario
from aplicacion.errores import SolicitudInvalida
from aplicacion.seguridad import (LimitadorIntentos, cifrar_contrasena, extraer_token, generar_token,
                                  huella_token, verificar_contrasena)

ADMINISTRADOR = Usuario(1, "Admin", "a@x.co", dominio.ROL_ADMINISTRADOR)
TECNICO = Usuario(2, "Tec", "t@x.co", dominio.ROL_TECNICO)
OTRO_TECNICO = Usuario(3, "Tec2", "t2@x.co", dominio.ROL_TECNICO)
CLIENTE = Usuario(4, "Cli", "c@x.co", dominio.ROL_CLIENTE)
OTRO_CLIENTE = Usuario(5, "Cli2", "c2@x.co", dominio.ROL_CLIENTE)


def _ticket(estado="asignado", tecnico_id=2, cliente_id=4):
    return Ticket(1, "t", "d", "media", estado, cliente_id, tecnico_id, "2026-01-01T00:00:00+00:00", None)


# ---------------- Dominio: matriz completa de transiciones ----------------
_PERMITIDAS = {("abierto", "asignado"), ("asignado", "en_progreso"), ("en_progreso", "resuelto"),
               ("resuelto", "cerrado"), ("resuelto", "en_progreso")}


@pytest.mark.parametrize("actual", dominio.ESTADOS)
@pytest.mark.parametrize("nuevo", dominio.ESTADOS)
def prueba_cu01_matriz_de_transiciones(actual, nuevo):
    assert dominio.transicion_permitida(actual, nuevo) == ((actual, nuevo) in _PERMITIDAS)


def prueba_cu02_estado_desconocido_no_tiene_transiciones():
    assert not dominio.transicion_permitida("inexistente", "abierto")


@pytest.mark.parametrize("usuario, esperado", [
    (ADMINISTRADOR, True), (TECNICO, True), (OTRO_TECNICO, False), (CLIENTE, True), (OTRO_CLIENTE, False)])
def prueba_cu03_politica_ver_ticket(usuario, esperado):
    assert dominio.puede_ver_ticket(usuario, _ticket()) is esperado


def prueba_cu04_tecnico_no_ve_ticket_sin_asignar():
    assert not dominio.puede_ver_ticket(TECNICO, _ticket(tecnico_id=None))


@pytest.mark.parametrize("usuario, nuevo, esperado", [
    (ADMINISTRADOR, "cerrado", True), (CLIENTE, "cerrado", True), (OTRO_CLIENTE, "cerrado", False),
    (TECNICO, "cerrado", False),
    (TECNICO, "en_progreso", True), (OTRO_TECNICO, "en_progreso", False),
    (ADMINISTRADOR, "en_progreso", False), (CLIENTE, "en_progreso", False), (CLIENTE, "resuelto", False)])
def prueba_cu05_politica_cambiar_estado(usuario, nuevo, esperado):
    assert dominio.puede_cambiar_estado(usuario, _ticket(), nuevo) is esperado


def prueba_cu06_roles_del_usuario():
    assert ADMINISTRADOR.es_administrador and not ADMINISTRADOR.es_tecnico and not ADMINISTRADOR.es_cliente
    assert TECNICO.es_tecnico and CLIENTE.es_cliente
    assert set(ADMINISTRADOR.a_diccionario()) == {"id", "nombre", "correo", "rol"}


# ---------------- Validaciones ----------------
@pytest.mark.parametrize("correo", ["ana@cliente.co", "  ANA@Cliente.CO ", "a.b+c@sub.dominio.com"])
def prueba_cu07_correos_validos(correo):
    assert validaciones.correo({"correo": correo}) == correo.strip().lower()


@pytest.mark.parametrize("correo", ["", "sin-arroba", "a@b", "a@@b.co", "a b@c.co", "@c.co", "a@.",
                                    None, 123, ["a@b.co"], "a" * 250 + "@b.co"])
def prueba_cu08_correos_invalidos(correo):
    with pytest.raises(SolicitudInvalida):
        validaciones.correo({"correo": correo})


@pytest.mark.parametrize("contrasena, valida", [
    ("Clave12", False),                 # 7: por debajo del límite
    ("Clave123", True),                 # 8: límite inferior
    ("a1" * 64, True),                  # 128: límite superior
    ("a1" * 64 + "x", False),           # 129: por encima del límite
    ("solamenteletras", False), ("1234567890", False),
    ("", False), (None, False), (12345678, False)])
def prueba_cu09_valores_limite_contrasena(contrasena, valida):
    if valida:
        assert validaciones.contrasena({"contrasena": contrasena}) == contrasena
    else:
        with pytest.raises(SolicitudInvalida):
            validaciones.contrasena({"contrasena": contrasena})


def prueba_cu10_texto_obligatorio_recorta_y_limita():
    assert validaciones.texto_obligatorio({"t": "  hola  "}, "t", 4) == "hola"
    for valor in (None, "", "   ", 5, {"a": 1}, "12345"):
        with pytest.raises(SolicitudInvalida):
            validaciones.texto_obligatorio({"t": valor}, "t", 4)


@pytest.mark.parametrize("valor, esperado", [
    (5, 5), (0, None), (-1, None), (True, None), ("5", None), (5.0, None), (None, None)])
def prueba_cu11_identificador(valor, esperado):
    assert validaciones.identificador(valor) == esperado


def prueba_cu12_opcion():
    assert validaciones.opcion("alta", dominio.PRIORIDADES, "x") == "alta"
    for valor in ("ALTA", None, ["alta"], 1):
        with pytest.raises(SolicitudInvalida):
            validaciones.opcion(valor, dominio.PRIORIDADES, "x")


# ---------------- Seguridad ----------------
def prueba_cu13_tokens_unicos_y_huella_determinista():
    tokens = {generar_token() for _ in range(200)}
    assert len(tokens) == 200 and all(len(t) >= 40 for t in tokens)
    token = next(iter(tokens))
    assert huella_token(token) == huella_token(token) != token and len(huella_token(token)) == 64


@pytest.mark.parametrize("encabezado, esperado", [
    ("Bearer abc", "abc"), ("Bearer   abc  ", "abc"), ("Bearer ", None), ("bearer abc", None),
    ("Basic abc", None), ("", None), ("abc", None)])
def prueba_cu14_extraer_token(encabezado, esperado):
    assert extraer_token(encabezado) == esperado


def prueba_cu15_verificar_contrasena():
    hash_guardado = cifrar_contrasena("Clave1234", "pbkdf2:sha256:1000")
    assert "Clave1234" not in hash_guardado
    assert verificar_contrasena(hash_guardado, "Clave1234")
    assert not verificar_contrasena(hash_guardado, "clave1234")
    assert not verificar_contrasena(None, "Clave1234")


class _RelojFalso:
    def __init__(self):
        self.ahora = 1000.0

    def __call__(self):
        return self.ahora


def prueba_cu16_limitador_bloquea_y_libera_con_el_tiempo():
    reloj = _RelojFalso()
    limitador = LimitadorIntentos(3, 60, reloj=reloj)
    for _ in range(2):
        limitador.registrar_fallo("ip|a")
    assert not limitador.esta_bloqueado("ip|a")
    limitador.registrar_fallo("ip|a")
    assert limitador.esta_bloqueado("ip|a")
    assert not limitador.esta_bloqueado("ip|b"), "Las claves son independientes"
    reloj.ahora += 61
    assert not limitador.esta_bloqueado("ip|a"), "Los fallos vencen al pasar la ventana"


def prueba_cu17_limitador_ventana_deslizante_y_reinicio():
    reloj = _RelojFalso()
    limitador = LimitadorIntentos(2, 60, reloj=reloj)
    limitador.registrar_fallo("k")
    reloj.ahora += 50
    limitador.registrar_fallo("k")
    assert limitador.esta_bloqueado("k")
    reloj.ahora += 11  # vence solo el primer fallo
    assert not limitador.esta_bloqueado("k")
    limitador.registrar_fallo("k")
    assert limitador.esta_bloqueado("k")
    limitador.reiniciar("k")
    assert not limitador.esta_bloqueado("k")


# ---------------- Configuración ----------------
def prueba_cu18_configuracion_desde_entorno(monkeypatch):
    monkeypatch.setenv("TICKETS_RUTA_BD", "otra.db")
    monkeypatch.setenv("TICKETS_ADMINISTRADOR_CORREO", "jefe@x.co")
    monkeypatch.setenv("TICKETS_ADMINISTRADOR_CONTRASENA", "Secreta123")
    monkeypatch.setenv("TICKETS_MINUTOS_SESION", "30")
    monkeypatch.delenv("TICKETS_MAX_INTENTOS_INGRESO", raising=False)
    configuracion = Configuracion.desde_entorno()
    assert configuracion.ruta_base_datos == "otra.db" and configuracion.minutos_sesion == 30
    assert configuracion.correo_administrador == "jefe@x.co" and configuracion.max_intentos_ingreso == 5
    assert not configuracion.modo_pruebas and configuracion.metodo_cifrado_contrasena is None


def prueba_cu19_configuracion_con_entero_invalido(monkeypatch):
    monkeypatch.setenv("TICKETS_MINUTOS_SESION", "muchos")
    with pytest.raises(RuntimeError):
        Configuracion.desde_entorno()


# ---------------- Base de datos ----------------
def prueba_cu20_transaccion_revierte_todo_ante_un_error():
    bd = BaseDatos(":memory:")
    try:
        with pytest.raises(RuntimeError):
            with bd.transaccion() as repos:
                repos.usuarios.crear("A", "a@x.co", "hash", dominio.ROL_CLIENTE)
                raise RuntimeError("falla a mitad de la operación")
        with bd.transaccion() as repos:
            assert not repos.usuarios.existe_correo("a@x.co")
    finally:
        bd.cerrar()


def prueba_cu21_esquema_rechaza_valores_fuera_del_dominio():
    import sqlite3
    bd = BaseDatos(":memory:")
    try:
        with pytest.raises(sqlite3.IntegrityError):
            with bd.transaccion() as repos:
                repos.usuarios.crear("A", "a@x.co", "hash", "superusuario")
        with pytest.raises(sqlite3.IntegrityError):
            with bd.transaccion() as repos:
                repos.tickets.crear("t", "d", "media", "abierto", 999, "2026")  # cliente inexistente
    finally:
        bd.cerrar()


def prueba_cu22_transacciones_concurrentes_no_se_pisan():
    bd = BaseDatos(":memory:")
    try:
        with bd.transaccion() as repos:
            cliente_id = repos.usuarios.crear("C", "c@x.co", "hash", dominio.ROL_CLIENTE)

        def crear_varios():
            for _ in range(25):
                with bd.transaccion() as repos:
                    repos.tickets.crear("t", "d", "media", "abierto", cliente_id, "2026")

        hilos = [threading.Thread(target=crear_varios) for _ in range(8)]
        for hilo in hilos:
            hilo.start()
        for hilo in hilos:
            hilo.join()
        with bd.transaccion() as repos:
            tickets = repos.tickets.listar_todos()
        assert len(tickets) == 200 and len({t.id for t in tickets}) == 200
    finally:
        bd.cerrar()
