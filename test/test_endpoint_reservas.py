# 'Navegador falso' para hacer peticiones a la app sin arrancar el servidor
from fastapi.testclient import TestClient
# La app real, la que se va a probar
from interfaz.app import app
# La 'cafetera' real de la ruta, para poder sustituirla en los tests
from interfaz.routers.reservas import get_ruta
# Para PREPARAR los archivos de prueba antes de cada test: vaciarlos ([]) o rellenarlos con pistas/reservas de ejemplo
from persistencia.repositorio import guardar_pista
# La ruta real de PISTAS (producción): la importo para poder decirle a FastAPI que la sustituya en los tests
from interfaz.routers.pistas import get_ruta_pistas
# Clase Pista del dominio: guardar_pista necesita objetos Pista para preparar el club de prueba
# (al endpoint se le habla en JSON/URL; Pista solo se usa para montar el escenario)
from dominio.modelos import Pista, Reserva, crear_reserva, PistaNoExiste
#Usamos como tipo UUID
from uuid import UUID, uuid4
# os: acceso al sistema; os.environ es el "tablón" con las variables de entorno
import os

# Crea el "navegador falso": un cliente que hace peticiones HTTP (POST, GET...) a nuestra app
# directamente en memoria, sin arrancar el servidor con fastapi dev. Así los tests pueden
# llamar a /pista como lo haría un usuario desde /docs, pero de forma automática y repetible.
cliente = TestClient(app)

# Datos de una reserva libre, en formato de ENTRADA (con id y rol)
datos_reserva = {
    "pista": 1,
    "usuarios": [
        {"id": 1, "nombre": "Miguel", "apellidos": "Hidalgo", "rol": "socio"},
        {"id": 2, "nombre": "Carlos", "apellidos": "Hidalgo", "rol": "socio"}
    ],
    "fecha_inicio": "2026-10-12T18:00:00",
    "fecha_fin": "2026-10-12T19:30:00",
}

# Lo que debe devolver la API para esa reserva, en formato de SALIDA (sin id ni rol)
respuesta_esperada = {
    "pista": 1,
    "usuarios": [
        {"nombre": "Miguel", "apellidos": "Hidalgo"},
        {"nombre": "Carlos", "apellidos": "Hidalgo"}
    ],
    "fecha_inicio": "2026-10-12T18:00:00",
    "fecha_fin": "2026-10-12T19:30:00"
}

# Reserva pegada a la anterior: empieza a las 19:30, justo cuando acaba la otra
#Tambien usare esta reserva para el test_consulta_disponibilidad_pistas
datos_reserva_limite = {
    "pista": 1,
    "usuarios": [
        {"id": 1, "nombre": "Miguel", "apellidos": "Hidalgo", "rol": "socio"},
        {"id": 2, "nombre": "Carlos", "apellidos": "Hidalgo", "rol": "socio"}
    ],
    "fecha_inicio": "2026-10-12T19:30:00",
    "fecha_fin": "2026-10-12T21:30:00",
}

# Reserva que se pisa con la primera (de 18:30 a 21:00)
datos_reserva_solapa = {
    "pista": 1,
    "usuarios": [
        {"id": 1, "nombre": "Miguel", "apellidos": "Hidalgo", "rol": "socio"},
        {"id": 2, "nombre": "Carlos", "apellidos": "Hidalgo", "rol": "socio"}
    ],
    "fecha_inicio": "2026-10-12T18:30:00",
    "fecha_fin": "2026-10-12T21:00:00",
}

# Reserva que se pisa con la primera (de 18:30 a 21:00)
reserva_pista_no_existe = {
    "pista": 7,
    "usuarios": [
        {"id": 1, "nombre": "Miguel", "apellidos": "Hidalgo", "rol": "socio"},
        {"id": 2, "nombre": "Carlos", "apellidos": "Hidalgo", "rol": "socio"}
    ],
    "fecha_inicio": "2026-10-12T18:30:00",
    "fecha_fin": "2026-10-12T21:00:00",
}

# Reserva en la pista 7, que NO existe en el club (el test no la crea) -> el router debe responder 404
datos_reserva_pista_inexistente = {
    "pista": 7,
    "usuarios": [
        {"id": 1, "nombre": "Miguel", "apellidos": "Hidalgo", "rol": "socio"},
        {"id": 2, "nombre": "Carlos", "apellidos": "Hidalgo", "rol": "socio"}
    ],
    "fecha_inicio": "2026-10-12T18:00:00",
    "fecha_fin": "2026-10-12T19:30:00",
}

#creo un par de pistas ya que necesitamos comprobar si las pistas existen 
pista_1 = Pista(1)
pista_2 = Pista(2)

RUTA_PRUEBA_PISTA = os.environ["DATABASE_URL_TEST"]

# 'Cafetera de juguete': devuelve la ruta de prueba en vez de la real
def get_ruta_test() -> str:
    # Devuelve la constante
    return os.environ["DATABASE_URL_TEST"]

# Sustituta de get_ruta_pistas: con dependency_overrides, FastAPI entregará esta ruta de prueba en lugar de la real
def get_ruta_test_pistas() -> str:
    # Devuelve la ruta del archivo de pistas de prueba
    return RUTA_PRUEBA_PISTA

# TEST: una reserva libre se acepta (200) y la respuesta no lleva id ni rol
def test_reserva_libre_se_acepta() -> None:
    # Preparar: cuando el endpoint pida get_ruta, FastAPI le dará get_ruta_test
    app.dependency_overrides[get_ruta] = get_ruta_test
    # Preparar: la pista 1 tiene que existir (la reserva apunta a ella con una foreign key)
    guardar_pista([Pista(1)],RUTA_PRUEBA_PISTA)
    # Ejecutar: POST con la reserva (como si fuera un socio desde la web)
    respuesta = cliente.post("/reserva",json = datos_reserva )
    # Comprobar: se aceptó
    assert respuesta.status_code == 200
    #Para poder comparar tengo que quitar el id
    respuesta_json = respuesta.json()
    id = respuesta_json.pop("id")
    #Compruebo que id es un str con isinstance
    assert isinstance(id,str)
    # Comprobar: la respuesta tiene la forma de ReservaOut
    assert respuesta_json == respuesta_esperada
    # Limpiar: quita la sustitución para no afectar a otros tests
    app.dependency_overrides.clear()

# TEST: una reserva pegada a otra (empieza cuando acaba la anterior) se acepta
def test_reserva_limite() -> None:
    # Preparar: usar la ruta de prueba
    app.dependency_overrides[get_ruta] = get_ruta_test
    # Preparar: la pista 1 tiene que existir (la reserva apunta a ella con una foreign key)
    guardar_pista([Pista(1)],RUTA_PRUEBA_PISTA)
    # Preparar: ocupar la franja de 18:00 a 19:30
    respuesta_previa = cliente.post("/reserva", json = datos_reserva)
    # Ejecutar: reserva que empieza a las 19:30
    respuesta = cliente.post("/reserva", json = datos_reserva_limite)
    # Comprobar: la preparación funcionó
    assert respuesta_previa.status_code == 200
    # Comprobar: la pegada se acepta
    assert respuesta.status_code == 200
    # Limpiar
    app.dependency_overrides.clear()

# TEST: una reserva que se pisa con otra se rechaza (409)
def test_reserva_solapa() -> None:
    # Preparar: usar la ruta de prueba
    app.dependency_overrides[get_ruta] = get_ruta_test
    # Preparar: la pista 1 tiene que existir (la reserva apunta a ella con una foreign key)
    guardar_pista([Pista(1)],RUTA_PRUEBA_PISTA)
    # Preparar: ocupar la franja de 18:00 a 19:30
    respuesta_previa = cliente.post("/reserva", json = datos_reserva)
    # Ejecutar: reserva de 18:30 a 21:00 (se pisa con la anterior)
    respuesta = cliente.post("/reserva", json = datos_reserva_solapa)
    # Comprobar: la preparación funcionó
    assert respuesta_previa.status_code == 200
    # Comprobar: se rechaza con 409
    assert respuesta.status_code == 409
    # Comprobar: el mensaje de error que devuelve la API
    assert respuesta.json() == {"detail":"Esa franja ya esta reservada"}
    # Limpiar
    app.dependency_overrides.clear()

#Test: consulta de las pistas disponibles cuando un posible usuario quiere reservar una fecha de inicio y fin
def test_consulta_disponibilidad_pistas() -> None:
    #Guardo varias pistas en el archivo de test
    guardar_pista([Pista(1),Pista(2)],RUTA_PRUEBA_PISTA)
    #hago el cambio de archivo sobre el que hago el test con dependency_overrides
    #hay que aplicarlo tanto para el archivo de reservas como el de pistas
    app.dependency_overrides[get_ruta] = get_ruta_test
    app.dependency_overrides[get_ruta_pistas] = get_ruta_test_pistas
    #Creo una reserva para comprobar la funcionalidad 
    respuesta_reserva = cliente.post("/reserva", json = datos_reserva)
    #ejecuto consulta de reserva
    respuesta = cliente.get(
        "/reserva/disponibilidad", 
        params = {
            "fecha_inicio": "2026-10-12T18:00:00",
            "fecha_fin": "2026-10-12T19:30:00"
        }
    )
    #Comprobamos que la respuesta del guardado de la reserva es 200
    assert respuesta_reserva.status_code == 200
    #Comprobamos que la consulta de disponibilidad (el GET) respondió 200
    assert respuesta.status_code == 200
    #Comprobamos que la respuesta, la lista es = [{"numero": 2 }]
    assert respuesta.json() == [{"numero": 2}]
    #Limpiamos el depends 
    app.dependency_overrides.clear()

#Tests de DELETE /reserva/{id}: uno por caso, para que el nombre del que falle diga qué se ha roto
#  200 -> la reserva existe y se cancela | 404 -> el id no es de ninguna reserva | 422 -> el id no tiene forma de UUID
#TEST: cancelar una reserva que existe -> 200
def test_cancelar_reserva_200() -> None:
    #Pasos: 
    #hago el cambio de archivo sobre el que hago el test con dependency_overrides
    app.dependency_overrides[get_ruta] = get_ruta_test
    # Preparar: la pista 1 tiene que existir (la reserva apunta a ella con una foreign key)
    guardar_pista([Pista(1)],RUTA_PRUEBA_PISTA)
    #2. Guardamos una nueva reserva, en este caso usamos un post que convierte directamente los datos 
    #json en objeto reserva
    respuesta_creacion_reserva = cliente.post("/reserva", json= datos_reserva)
    #Comprobamos que la respuesta es correcta
    assert respuesta_creacion_reserva.status_code == 200
    #obtenemos el id de la reserva
    id_respuesta_creacion_reserva = respuesta_creacion_reserva.json()["id"]
    #Hacemos el delete de ese id que acabamos de obtener
    respuesta_borrado = cliente.delete(f"/reserva/{id_respuesta_creacion_reserva}")
    #la respuesta de borrado ha tenido que ser 200
    assert respuesta_borrado.status_code == 200
    #Limpiar: quitamos el aviso a FastAPI para no afectar a otros tests
    app.dependency_overrides.clear()

#TEST: cancelar un id que no es de ninguna reserva -> 404 (el nuestro, no el de "ruta no encontrada")
def test_cancelar_reserva_404() -> None:
    #Pasos:
    #hago el cambio de archivo sobre el que hago el test con dependency_overrides
    app.dependency_overrides[get_ruta] = get_ruta_test
    # Preparar: la pista 1 tiene que existir (la reserva apunta a ella con una foreign key)
    guardar_pista([Pista(1)],RUTA_PRUEBA_PISTA)
    #2. Creamos una reserva por POST: así el archivo NO está vacío y probamos "hay reservas, pero no ESA"
    respuesta_esperada = cliente.post("/reserva", json = datos_reserva)
    #3. comprobamos que la respuesta es 200
    assert respuesta_esperada.status_code == 200
    #fabricamos un id válido (forma de UUID) que no es de ninguna reserva
    id_inexistente = uuid4()
    #intentamos cancelar ese id inexistente
    respuesta_borrado = cliente.delete(f"/reserva/{id_inexistente}")
    #respuesta de este borrado tiene que ser 404
    assert respuesta_borrado.status_code == 404
    #comprobamos que es NUESTRO 404 (el mensaje del endpoint), no el "Not Found" de una ruta mal escrita
    assert respuesta_borrado.json() == {'detail': 'id de reserva no existe'}
    #Limpiar: quitamos el aviso a FastAPI para no afectar a otros tests
    app.dependency_overrides.clear()

#TEST: cancelar con un id que no tiene forma de UUID -> 422 (lo rechaza FastAPI antes de llegar a nuestro código)
def test_cancelar_reserva_422() -> None:
    #Pasos:
    #1. hago el cambio de archivo sobre el que hago el test con dependency_overrides
    app.dependency_overrides[get_ruta] = get_ruta_test
    #un texto que NO tiene forma de UUID
    valor_incorrecto = "valor_incorrecto"
    #intentamos cancelar con ese valor en la ruta
    respuesta_esperada = cliente.delete(f"/reserva/{valor_incorrecto}")
    #la respuesta tiene que ser 422: FastAPI no puede convertir el texto en UUID
    assert respuesta_esperada.status_code == 422
    #Limpiar: quitamos el aviso a FastAPI para no afectar a otros tests
    app.dependency_overrides.clear()

#TEST: intentamos hacer una reserva para una pista que no existe
def test_reserva_pista_no_existe_404() -> None:
    #pasos:
    #1. hago el cambio sobre el archivo sobre el que se va a hacer el test con dependecy_overides
    app.dependency_overrides[get_ruta] = get_ruta_test
    #le pasamos a router la reserva mala
    respuesta = cliente.post("/reserva", json = datos_reserva_pista_inexistente)
    #la respuesta tiene que tener un codigo 404
    assert respuesta.status_code == 404
    #el texto que devuelve la respuesta esperada es 
    assert respuesta.json() == {'detail':'Pista no existente'}
    #quito el overrides
    app.dependency_overrides.clear()


