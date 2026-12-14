import pytest

from aplicacion import crear_aplicacion
from aplicacion.configuracion import Configuracion
from pruebas.utilidades import ADMINISTRADOR, CONTRASENA_PRUEBA, cabecera, iniciar_sesion, registrar


def configuracion_prueba(**cambios) -> Configuracion:
    correo, contrasena = ADMINISTRADOR
    valores = {"ruta_base_datos": ":memory:", "correo_administrador": correo,
               "contrasena_administrador": contrasena, "modo_pruebas": True,
               # Cifrado liviano solo para que la suite corra rápido; producción usa scrypt.
               "metodo_cifrado_contrasena": "pbkdf2:sha256:1000"}
    valores.update(cambios)
    return Configuracion(**valores)


@pytest.fixture
def aplicacion():
    aplicacion = crear_aplicacion(configuracion_prueba())
    yield aplicacion
    aplicacion.extensions["base_datos"].cerrar()  # cierra la conexión (evita ResourceWarning)


@pytest.fixture
def cliente_http(aplicacion):
    return aplicacion.test_client()


@pytest.fixture
def actores(cliente_http):
    """Crea un administrador, dos técnicos y dos clientes, y devuelve sus sesiones."""
    datos = {"administrador": iniciar_sesion(cliente_http, *ADMINISTRADOR)}
    for alias, correo in [("tec1", "tec1@sunenergy.co"), ("tec2", "tec2@sunenergy.co")]:
        cliente_http.post("/usuarios", headers=cabecera(datos["administrador"]["token"]),
                          json={"nombre": alias, "correo": correo, "contrasena": CONTRASENA_PRUEBA,
                                "rol": "tecnico"})
        datos[alias] = iniciar_sesion(cliente_http, correo)
    for alias, correo in [("cli1", "ana@cliente.co"), ("cli2", "luis@cliente.co")]:
        registrar(cliente_http, alias, correo)
        datos[alias] = iniciar_sesion(cliente_http, correo)
    return datos


@pytest.fixture
def ticket(cliente_http, actores):
    respuesta = cliente_http.post(
        "/tickets", headers=cabecera(actores["cli1"]["token"]),
        json={"titulo": "Inversor no enciende", "descripcion": "El inversor del panel no enciende desde ayer",
              "prioridad": "alta"})
    return respuesta.get_json()["id"]
