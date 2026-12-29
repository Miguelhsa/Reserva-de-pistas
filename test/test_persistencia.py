#importo de persistencia las funciones de guardar y cargar
from persistencia.repositorio import guardar_pista, cargar_pista, cargar_reservas_que_solapan, guardar_reserva,insertar_reserva, cargar_reserva, cargar_reserva_por_id,borrar_reserva, cargar_reservas_en_franja
#importo el modelo de clase Pista
from dominio.modelos import Pista, Usuario, Reserva
# os: acceso al sistema; os.environ es el "tablón" con las variables de entorno
import os
#importamos datetime
from datetime import datetime
#uuid4: fabrica un UUID al azar (para el test del id inexistente)
from uuid import uuid4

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

#test: pistas que se solapan, misma pista horario que se solapa.
#primero tenemos que crear las pistas y las reservas
def test_cargar_reservas_que_solapan() -> None:
    # Preparar: las pistas tienen que existir antes que sus reservas (foreign key)
    guardar_pista([Pista(2), Pista(3)], RUTA_PRUEBA)
    # Un usuario cualquiera: cada reserva lleva al menos uno
    usuario = Usuario(1, "Miguel", "Hidalgo", "socio")
    # A: pista 2, 17:00-18:30 → SE PISA con la nueva (empieza antes, pero acaba después de las 18:00)
    reserva_a = Reserva(Pista(2), [usuario], datetime(2026, 12, 26, 17, 0), datetime(2026, 12, 26, 18, 30))
    # B: pista 2, 19:30-21:00 → pegada a la nueva (empieza justo cuando acaba): NO se pisa
    reserva_b = Reserva(Pista(2), [usuario], datetime(2026, 12, 26, 19, 30), datetime(2026, 12, 26, 21, 0))
    # C: pista 3, 18:00-19:30 → misma hora, pero OTRA pista: NO se pisa
    reserva_c = Reserva(Pista(3), [usuario], datetime(2026, 12, 26, 18, 0), datetime(2026, 12, 26, 19, 30))
    # Las tres quedan guardadas en la BBDD de tests
    guardar_reserva([reserva_a, reserva_b, reserva_c], RUTA_PRUEBA)
    # La nueva: pista 2, 18:00-19:30. NO se guarda: solo la usamos para preguntar
    nueva = Reserva(Pista(2), [usuario], datetime(2026, 12, 26, 18, 0), datetime(2026, 12, 26, 19, 30))
    #primero ejecutamos la funcion y guardamos el resultado en un variable
    listado_reservas_solapan = cargar_reservas_que_solapan(nueva,RUTA_PRUEBA)
    #hacemos un assert para asegurarnos que el resultado de la funcion es igual a reserva_a
    #primero con len ya que sabemos que solo va a devolver un elemento y luego con id 
    #hacemos listado_reservas_solapan[0].id ya que en la lista es el primer elemento y .id para llegar al atributo
    assert len(listado_reservas_solapan) == 1 and listado_reservas_solapan[0].id == reserva_a.id

#Test: test de insertar 
def test_insertar_reserva_no_toca_las_demas() -> None:
    #primero creo una serie de reservas
    guardar_pista([Pista(2), Pista(3)], RUTA_PRUEBA)
    # Un usuario cualquiera: cada reserva lleva al menos uno
    usuario = Usuario(1, "Miguel", "Hidalgo", "socio")
    #reserva_a
    reserva_a = Reserva(Pista(2), [usuario], datetime(2026, 12, 26, 17, 0), datetime(2026, 12, 26, 18, 30))
    # reserva_b
    reserva_b = Reserva(Pista(2), [usuario], datetime(2026, 12, 26, 19, 30), datetime(2026, 12, 26, 21, 0))
    # reserva_c
    reserva_c = Reserva(Pista(3), [usuario], datetime(2026, 12, 26, 18, 0), datetime(2026, 12, 26, 19, 30))
    # Las tres quedan guardadas en la BBDD de tests
    guardar_reserva([reserva_a, reserva_b, reserva_c], RUTA_PRUEBA)
    # nueva, que no pisa con ninguna
    nueva = Reserva(Pista(2), [usuario], datetime(2026, 12, 26, 9, 0), datetime(2026, 12, 26, 10, 30))
    #inserto la reserva en la bbdd, no debe afectar al resto
    insertar_reserva(nueva, RUTA_PRUEBA)
    #como no devuelve nada, deberia tener las resevas a, b, c y la nueva y para eso cargo las reservas que acabo de guardar
    lista_reservas_guardadas = cargar_reserva(RUTA_PRUEBA) 
    #Tengo que comprobar una a una que estan
    assert len(lista_reservas_guardadas) == 4
    #compruebo que cada una de las reservas esta en la lista entregada
    assert reserva_a in lista_reservas_guardadas
    assert reserva_b in lista_reservas_guardadas
    assert reserva_c in lista_reservas_guardadas
    assert nueva in lista_reservas_guardadas


# Test: cargar_reserva_por_id trae SOLO la reserva de ese id, con TODOS sus jugadores
def test_cargar_reserva_por_id_existe() -> None:
    # Preparar: la pista tiene que existir antes que sus reservas (foreign key)
    guardar_pista([Pista(2)], RUTA_PRUEBA)
    # Dos jugadores: el JOIN dará 2 filas y la función debe juntarlos en UNA reserva
    miguel = Usuario(1, "Miguel", "Hidalgo", "socio")
    carlos = Usuario(2, "Carlos", "Hidalgo", "socio")
    # La reserva que vamos a pedir. Su id ya existe desde aquí: lo genera el DOMINIO al crearla
    reserva_a = Reserva(Pista(2), [miguel, carlos], datetime(2026, 12, 26, 17, 0), datetime(2026, 12, 26, 18, 30))
    # Otra reserva distinta: NO debe aparecer en el resultado
    reserva_b = Reserva(Pista(2), [miguel], datetime(2026, 12, 26, 19, 0), datetime(2026, 12, 26, 20, 30))
    # Las dos quedan guardadas en la BBDD de tests
    guardar_reserva([reserva_a, reserva_b], RUTA_PRUEBA)

    # Ejecutar: pedimos solo la A, por su id
    resultado = cargar_reserva_por_id(reserva_a.id, RUTA_PRUEBA)

    # Comprobar: una lista con exactamente la A ENTERA (con sus dos jugadores).
    # Aquí sí se puede comparar el objeto completo: la consulta tiene JOIN y trae los usuarios.
    # Si faltara un jugador o viniera la B, este assert fallaría.
    assert resultado == [reserva_a]

# Test: con un id que no es de ninguna reserva, devuelve una lista vacía (el dominio lo convertirá en 404)
def test_cargar_reserva_por_id_no_existe() -> None:
    # Preparar: nada. El fixture deja la BBDD vacía, así que cualquier id es inexistente.
    # uuid4() fabrica un UUID nuevo al azar: el tipo correcto, sin inventarlo a mano
    id_inexistente = uuid4()

    # Ejecutar
    resultado = cargar_reserva_por_id(id_inexistente, RUTA_PRUEBA)

    # Comprobar: lista vacía. `not []` es True (una lista vacía cuenta como falso)
    assert not resultado

#Test: borrar una reserva existente
def test_borrar_reserva() -> None:
    #pasos: 
    #primero creo una reserva y con su id la borro.
    #muy similar a los pasos anteriores de la funcion test_cargar_reserva_por_id_existe
    # Preparar: la pista tiene que existir antes que sus reservas (foreign key)
    guardar_pista([Pista(2)], RUTA_PRUEBA)
    # Dos jugadores: el JOIN dará 2 filas y la función debe juntarlos en UNA reserva
    miguel = Usuario(1, "Miguel", "Hidalgo", "socio")
    carlos = Usuario(2, "Carlos", "Hidalgo", "socio")
    # La reserva que vamos a pedir. Su id ya existe desde aquí: lo genera el DOMINIO al crearla
    reserva_a = Reserva(Pista(2), [miguel, carlos], datetime(2026, 12, 26, 17, 0), datetime(2026, 12, 26, 18, 30))
    # Otra reserva distinta: NO debe aparecer en el resultado
    reserva_b = Reserva(Pista(2), [miguel], datetime(2026, 12, 26, 19, 0), datetime(2026, 12, 26, 20, 30))
    # Las dos quedan guardadas en la BBDD de tests
    guardar_reserva([reserva_a, reserva_b], RUTA_PRUEBA)

    #borro la reserva_a, pero necesito su id
    resultado = cargar_reserva_por_id(reserva_a.id, RUTA_PRUEBA)
    borrar_reserva(resultado[0].id, RUTA_PRUEBA)
    #para comprobar que se ha borrado confirmamos que lo que queda es la reserva b
    assert cargar_reserva(RUTA_PRUEBA) == [reserva_b]

#Test: cargar_reservas_en_franja. Necesitamos crear varias reservas. Algo comun a otros test
def test_cargar_reservas_en_franja() -> None:
    #primero creo una serie de reservas
    guardar_pista([Pista(2), Pista(3)], RUTA_PRUEBA)
    # Un usuario cualquiera: cada reserva lleva al menos uno
    usuario = Usuario(1, "Miguel", "Hidalgo", "socio")
    #reserva_a
    reserva_a = Reserva(Pista(2), [usuario], datetime(2026, 12, 26, 17, 0), datetime(2026, 12, 26, 18, 30))
    # reserva_b
    reserva_b = Reserva(Pista(2), [usuario], datetime(2026, 12, 26, 19, 30), datetime(2026, 12, 26, 21, 0))
    # reserva_c
    reserva_c = Reserva(Pista(3), [usuario], datetime(2026, 12, 26, 18, 0), datetime(2026, 12, 26, 19, 30))
    # Las tres quedan guardadas en la BBDD de tests
    guardar_reserva([reserva_a, reserva_b, reserva_c], RUTA_PRUEBA)
    #le paso a la funcion que quiero testear una hora inicio y fin, que deberia devolver reserva_a
    lista_reservas_solapan = cargar_reservas_en_franja(datetime(2026, 12, 26, 17, 0),datetime(2026, 12, 26, 18, 0), RUTA_PRUEBA)
    #comprobamos que la respues de cargar_reservas_en_franja devuelve 1 reserva que es la reserva que pisa
    assert lista_reservas_solapan[0].id == reserva_a.id