
#importamos pytest fixture
import pytest
#cargamos las variables de entorno
from dotenv import load_dotenv
#importamos psycopg que es para conectarnos a postges
import psycopg
# os: acceso al sistema; os.environ es el "tablón" con las variables de entorno
import os

# Copia las variables del .env al "tablón" (os.environ) nada más arrancar
load_dotenv()

DATABASE_TEST = os.environ["DATABASE_URL_TEST"]

# FIXTURE: función que pytest ejecuta por su cuenta antes de cada test (autouse=True = sin que el test la pida).
# Como vive en conftest.py, aplica a TODOS los tests: cada uno arranca con las tablas vacías, sin depender de los demás.
#vaciar bbdd para siempre empezar desde 0
@pytest.fixture(autouse=True)
def vaciar_base_de_datos() -> None:
    #abrimos conexion con la bbdd 
    with psycopg.connect(DATABASE_TEST) as conexion:
        #vacia las tablas de datos con TRUNCATE para empezar siempre desde 0
        conexion.execute(
            """TRUNCATE pistas, usuarios, reservas, reserva_usuarios"""
        )