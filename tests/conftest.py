import pytest
from app import create_app


ADMIN = ("admin@sunenergy.co", "Admin2026*")


@pytest.fixture
def app():
    app = create_app(":memory:", *ADMIN)
    app.config["TESTING"] = True
    yield app
    app.config["CONN"].close()  # cierra la conexión (evita ResourceWarning)


@pytest.fixture
def client(app):
    return app.test_client()


def registrar(client, nombre, email, rol="cliente", password="Clave1234"):
    return client.post("/auth/register", json={"nombre": nombre, "email": email, "password": password, "rol": rol})


def login(client, email, password="Clave1234"):
    r = client.post("/auth/login", json={"email": email, "password": password})
    return r.get_json()


def h(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def actores(client):
    """Crea un administrador, dos técnicos y dos clientes, y devuelve sus sesiones."""
    datos = {"admin": login(client, *ADMIN)}
    for alias, email in [("tec1", "tec1@sunenergy.co"), ("tec2", "tec2@sunenergy.co")]:
        client.post("/usuarios", headers=h(datos["admin"]["token"]),
                    json={"nombre": alias, "email": email, "password": "Clave1234", "rol": "tecnico"})
        datos[alias] = login(client, email)
    for alias, email in [("cli1", "ana@cliente.co"), ("cli2", "luis@cliente.co")]:
        registrar(client, alias, email)
        datos[alias] = login(client, email)
    return datos


@pytest.fixture
def ticket(client, actores):
    r = client.post("/tickets", headers=h(actores["cli1"]["token"]),
                    json={"titulo": "Inversor no enciende", "descripcion": "El inversor del panel no enciende desde ayer",
                          "prioridad": "alta"})
    return r.get_json()["id"]
