"""Punto de entrada para ejecutar la API en local.

Uso:
    set TICKETS_ADMINISTRADOR_CORREO=...    (o export en Linux/macOS)
    set TICKETS_ADMINISTRADOR_CONTRASENA=...
    python ejecutar.py

En producción use un servidor WSGI (por ejemplo `waitress-serve --call aplicacion:crear_aplicacion`)
detrás de HTTPS; nunca el servidor de desarrollo ni el modo depuración.
"""
from aplicacion import crear_aplicacion

if __name__ == "__main__":
    crear_aplicacion().run(host="127.0.0.1", port=5000, debug=False)
