#importo de persistencia las funciones de guardar y cargar
from persistencia.repositorio import guardar_pista, cargar_pista
#importo el modelo de clase Pista
from dominio.modelos import Pista
# os: acceso al sistema; os.environ es el "tablón" con las variables de entorno
import os

# Dirección de la base de datos de tests (la nota DATABASE_URL_TEST de la mochila)
RUTA_PRUEBA = os.environ["DATABASE_URL_TEST"]

# test: las pistas que se guardan en disco vuelven iguales al cargarlas
def test_pistas_guardadas_se_cargan_iguales() -> None:
    # preparo las pistas originales que voy a guardar
    pistas_originales = [
        Pista(1),
        Pista(2)
    ]
    #llamo a la funcion guardar_pista y le paso los datos nuevos
    guardar_pista(pistas_originales,RUTA_PRUEBA)
    #compruebo que lo que ha guardado es igual a lo que le he pasado en el anterior paso
    #assert, si no se cumple error
    assert pistas_originales == cargar_pista(RUTA_PRUEBA)
    #limpio los datos 
    guardar_pista([],RUTA_PRUEBA)