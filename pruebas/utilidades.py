"""Funciones de apoyo para las pruebas."""

CONTRASENA_PRUEBA = "Clave1234"
ADMINISTRADOR = ("admin@sunenergy.co", "Admin2026*")


def registrar(cliente_http, nombre, correo, rol="cliente", contrasena=CONTRASENA_PRUEBA):
    return cliente_http.post("/autenticacion/registro",
                             json={"nombre": nombre, "correo": correo, "contrasena": contrasena, "rol": rol})


def ingresar(cliente_http, correo, contrasena=CONTRASENA_PRUEBA):
    return cliente_http.post("/autenticacion/ingreso", json={"correo": correo, "contrasena": contrasena})


def iniciar_sesion(cliente_http, correo, contrasena=CONTRASENA_PRUEBA):
    return ingresar(cliente_http, correo, contrasena).get_json()


def cabecera(token):
    return {"Authorization": f"Bearer {token}"}
