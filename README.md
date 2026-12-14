# Sistema de Gestión de Tickets de Soporte – Sun Energy

API REST en Python (Flask + SQLite) con su suite de pruebas en pytest.
Proyecto de la Semana 8 de Pruebas de Software y Aseguramiento de la Calidad (UNIMINUTO).

## Ejecutar
```bash
pip install -r requirements.txt
python -m pytest -v --cov=app      # 36 casos
python mutacion.py                 # prueba de mutación (10 mutantes)
```

## Contenido
- `app/__init__.py`: API (registro de clientes, alta de personal por el administrador, login, tickets, asignación, estados, comentarios, notificaciones y métricas).
- `tests/test_unitarias.py`: casos CP01–CP29. `tests/test_integracion_aceptacion.py`: CI01–CI03 y CA01–CA04.
- `reporte_v1_0.xml` / `reporte_v1_1.xml`: resultados JUnit. `mutacion_inicial.txt` / `mutacion_final.txt`: resultados de mutación.

Historial: v1.0 (24/32 aprobados, BUG-01 a BUG-06) → v1.1 (32/32) → casos CP26–CP29 por mutación (36/36, mutación 10/10, cobertura 91 %).
