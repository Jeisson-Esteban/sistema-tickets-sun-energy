"""Pruebas de seguridad (CS01–CS12) agregadas con la revisión de riesgos de la v2.0."""
import pytest

from aplicacion import crear_aplicacion
from aplicacion.configuracion import Configuracion
from aplicacion.seguridad import huella_token
from pruebas.conftest import configuracion_prueba
from pruebas.utilidades import ADMINISTRADOR, cabecera, ingresar, iniciar_sesion, registrar


def prueba_cs01_token_se_guarda_como_huella(aplicacion, cliente_http):
    token = iniciar_sesion(cliente_http, *ADMINISTRADOR)["token"]
    with aplicacion.extensions["base_datos"].transaccion() as repos:
        guardados = [f["token_hash"] for f in repos.conexion.execute("SELECT token_hash FROM usuarios")]
    assert token not in guardados and huella_token(token) in guardados


def prueba_cs02_sesion_vencida_es_rechazada():
    aplicacion = crear_aplicacion(configuracion_prueba(minutos_sesion=0))
    cliente_http = aplicacion.test_client()
    token = iniciar_sesion(cliente_http, *ADMINISTRADOR)["token"]
    assert cliente_http.get("/tickets", headers=cabecera(token)).status_code == 401
    aplicacion.extensions["base_datos"].cerrar()


def prueba_cs03_cerrar_sesion_invalida_el_token(cliente_http):
    token = iniciar_sesion(cliente_http, *ADMINISTRADOR)["token"]
    assert cliente_http.post("/autenticacion/salida", headers=cabecera(token)).status_code == 204
    assert cliente_http.get("/tickets", headers=cabecera(token)).status_code == 401


def prueba_cs04_bloqueo_por_intentos_fallidos(cliente_http):
    correo = ADMINISTRADOR[0]
    for _ in range(5):
        assert ingresar(cliente_http, correo, "Incorrecta1").status_code == 401
    # Bloqueado incluso con la contraseña correcta.
    assert ingresar(cliente_http, *ADMINISTRADOR).status_code == 429


def prueba_cs05_token_mal_formado_o_inventado(cliente_http):
    for valor in ("", "Bearer ", "Bearer inventado", "Basic abc"):
        assert cliente_http.get("/tickets", headers={"Authorization": valor}).status_code == 401


def prueba_cs06_tipos_invalidos_no_causan_error_interno(cliente_http, actores):
    token = actores["cli1"]["token"]
    assert registrar(cliente_http, 123, "x@y.co").status_code == 400
    assert cliente_http.post("/autenticacion/ingreso", json={"correo": 1, "contrasena": []}).status_code == 401
    assert cliente_http.post("/tickets", headers=cabecera(token), json=["no", "objeto"]).status_code == 400
    assert cliente_http.post("/tickets", headers=cabecera(token),
                             json={"titulo": {"a": 1}, "descripcion": "b"}).status_code == 400


def prueba_cs07_textos_demasiado_largos(cliente_http, actores):
    respuesta = cliente_http.post("/tickets", headers=cabecera(actores["cli1"]["token"]),
                                  json={"titulo": "a" * 201, "descripcion": "b"})
    assert respuesta.status_code == 400


def prueba_cs08_solicitud_demasiado_grande(cliente_http, actores):
    respuesta = cliente_http.post("/tickets", headers=cabecera(actores["cli1"]["token"]),
                                  json={"titulo": "a", "descripcion": "b" * 70_000})
    assert respuesta.status_code == 413


def prueba_cs09_cabeceras_de_seguridad(cliente_http):
    respuesta = cliente_http.get("/tickets")
    assert respuesta.headers["X-Content-Type-Options"] == "nosniff"
    assert respuesta.headers["X-Frame-Options"] == "DENY"
    assert respuesta.headers["Cache-Control"] == "no-store"


def prueba_cs10_contrasena_debe_combinar_letras_y_numeros(cliente_http):
    assert registrar(cliente_http, "Ana", "ana@cliente.co", contrasena="solamenteletras").status_code == 400


def prueba_cs11_sin_credenciales_de_administrador_no_arranca():
    with pytest.raises(RuntimeError):
        crear_aplicacion(Configuracion(ruta_base_datos=":memory:"))


def prueba_cs12_respuestas_no_exponen_secretos(cliente_http, actores, ticket):
    cuerpo = cliente_http.get("/tickets", headers=cabecera(actores["administrador"]["token"])).get_data(as_text=True)
    cuerpo += registrar(cliente_http, "Eva", "eva@cliente.co").get_data(as_text=True)
    assert "contrasena_hash" not in cuerpo and "token_hash" not in cuerpo


def prueba_cs13_personal_no_puede_crearse_como_cliente_ni_por_no_administrador(cliente_http, actores):
    datos = {"nombre": "X", "correo": "x@sunenergy.co", "contrasena": "Clave1234", "rol": "tecnico"}
    assert cliente_http.post("/usuarios", headers=cabecera(actores["tec1"]["token"]), json=datos).status_code == 403
    datos["rol"] = "cliente"
    assert cliente_http.post("/usuarios", headers=cabecera(actores["administrador"]["token"]),
                             json=datos).status_code == 400


def prueba_cs14_inyeccion_sql_no_tiene_efecto(cliente_http, actores):
    carga = "' OR '1'='1' --"
    assert ingresar(cliente_http, carga, carga).status_code == 401
    token = actores["cli1"]["token"]
    respuesta = cliente_http.post("/tickets", headers=cabecera(token),
                                  json={"titulo": "x'); DROP TABLE tickets; --", "descripcion": carga})
    assert respuesta.status_code == 201
    lista = cliente_http.get("/tickets", headers=cabecera(token)).get_json()
    assert lista[0]["titulo"] == "x'); DROP TABLE tickets; --"


def prueba_cs15_errores_http_en_json_sin_detalles(cliente_http):
    no_existe = cliente_http.get("/ruta/inexistente")
    assert no_existe.status_code == 404 and no_existe.get_json() == {"error": "Recurso no encontrado"}
    metodo = cliente_http.delete("/tickets")
    assert metodo.status_code == 405 and metodo.get_json() == {"error": "Método no permitido"}


def prueba_cs16_error_interno_no_expone_la_traza():
    aplicacion = crear_aplicacion(configuracion_prueba())
    aplicacion.config["PROPAGATE_EXCEPTIONS"] = False

    @aplicacion.get("/explota")
    def explota():
        raise ValueError("detalle interno secreto")

    respuesta = aplicacion.test_client().get("/explota")
    aplicacion.extensions["base_datos"].cerrar()
    assert respuesta.status_code == 500
    assert respuesta.get_json() == {"error": "Error interno del servidor"}
    assert "secreto" not in respuesta.get_data(as_text=True)


def prueba_cs17_produccion_no_acepta_cifrado_debil():
    configuracion = Configuracion(ruta_base_datos=":memory:", correo_administrador=ADMINISTRADOR[0],
                                  contrasena_administrador=ADMINISTRADOR[1],
                                  metodo_cifrado_contrasena="pbkdf2:sha256:1000")
    with pytest.raises(RuntimeError):
        crear_aplicacion(configuracion)


def prueba_cs18_contrasena_del_administrador_inicial_debe_ser_segura():
    configuracion = configuracion_prueba(contrasena_administrador="debil")
    from aplicacion.errores import SolicitudInvalida
    with pytest.raises(SolicitudInvalida):
        crear_aplicacion(configuracion)


def prueba_cs19_token_de_otro_usuario_no_da_sus_permisos(cliente_http, actores):
    """Un cliente con su propio token no accede a rutas de administrador ni de técnico."""
    token = cabecera(actores["cli1"]["token"])
    assert cliente_http.get("/reportes/metricas", headers=token).status_code == 403
    assert cliente_http.post("/usuarios", headers=token,
                             json={"nombre": "X", "correo": "x@x.co", "contrasena": "Clave1234"}).status_code == 403
