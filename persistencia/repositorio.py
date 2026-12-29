# Clases del dominio, para reconstruir los objetos al cargar
from dominio.modelos import Pista, Usuario, Reserva
#importamos psycopg que es para conectarnos a postges
import psycopg
#Usamos como tipo UUID
from uuid import UUID
#datetime: tipo de las fechas de la franja
from datetime import datetime

#Funcion guarda la lista de reservas en bbdd, importante manterner el orden de 
#las cosas que se guardan ya que son dependientes, o se guarda todo o no se guarda nada. 
#para eso usamos el with psycopg.connect
def guardar_reserva(reservas: list[Reserva], direccion: str) -> None:
    #pasos:
    #conectamos a la bbdd
    with psycopg.connect(direccion) as conexion:
        #1. borrar las tablas de reservar_usuarios
        conexion.execute(
            """DELETE FROM reserva_usuarios"""
        )
        #2. borrar las tabla reserva
        conexion.execute(
            """DELETE FROM reservas"""
        )
        #3. en caso de que haya usuarios nuevos crearlos
        for reserva in reservas:
            for usuario in reserva.usuarios:
                conexion.execute(
                    "INSERT INTO usuarios (id, nombre, apellidos, rol) VALUES (%s, %s, %s, %s) ON CONFLICT (id) DO NOTHING",
                    (usuario.id,usuario.nombre,usuario.apellidos,usuario.rol)
                )
        #4. guardar las todas las reservas existentes y las nuevas
        #aprovechamos el bucle anterior
            conexion.execute(
                "INSERT INTO reservas (id, pista, fecha_inicio, fecha_fin) VALUES (%s, %s, %s, %s) ON CONFLICT (id) DO NOTHING",
                (reserva.id,reserva.pista.numero,reserva.fecha_inicio,reserva.fecha_fin)
            )
        #5. guardar las reserva_usuarios
            for usuario in reserva.usuarios:
                conexion.execute(
                    "INSERT INTO reserva_usuarios (reserva_id, usuario_id) VALUES (%s,%s)",
                    (reserva.id,usuario.id)
                ) 

#funcion para cargar reserva
def cargar_reserva(direccion: str) -> list[Reserva]:
    #abre la conexion y la cierra sola al salir
    with psycopg.connect(direccion) as conexion:
        #ejecutamos la consulta
        cursor = conexion.execute(
        """SELECT reservas.id, reservas.pista,
        reservas.fecha_inicio, reservas.fecha_fin, 
        usuarios.id, usuarios.nombre, usuarios.apellidos, usuarios.rol
        FROM reservas
        JOIN reserva_usuarios
        ON reservas.id=reserva_usuarios.reserva_id
        JOIN usuarios
        ON reserva_usuarios.usuario_id=usuarios.id
        """)
        #Extraido todas las lineas correspondientes a la consulta,
        #Tener en cuenta que tendremos tantas filas como usuarios.id pertenecientes a esa reserva
        filas = cursor.fetchall()
        #creo un diccionario vacio donde hare un bucle para crear la Reserva
        reservas_por_id = {}
        #Bucle para crear la reserva, el id me lo habrán dado
        for fila in filas:
            if fila[0] not in reservas_por_id:
                #construyo una reserva con el id, es la primera vez que ve este id
                reservas_por_id[fila[0]] = Reserva (
                    Pista(fila[1]),
                    [], #usuarios
                    fila[2],
                    fila[3],
                    fila[0]
                )
            #hay que construir los usuarios, dentro del bucle
            usuario = Usuario(
                fila[4],
                fila[5],
                fila[6],
                fila[7]
            )
            #cada uno de los usuarios agregarlo a la reserva_por_id, que es un diccionario
            reservas_por_id[fila[0]].usuarios.append(usuario)
        #hay que convertirlo a lista
        return list(reservas_por_id.values())

#funcion: guardar pistas
def guardar_pista(pistas: list[Pista], direccion: str) -> None:
    #abrimos la conexion a la bbdd
    with psycopg.connect(direccion) as conexion:
        #como cada una está en diccionario, recorro cada una y guardo en la bbdd
        for pista in pistas:
            conexion.execute(
                "INSERT INTO pistas (numero) VALUES (%s) ON CONFLICT (numero) DO NOTHING", #Lo hacemos de esta manera para evitar inyecciones SQL
                (pista.numero,) 
            )

#funcion que usamos para cargar pistas desde la bbdd
def cargar_pista(direccion: str) -> list[Pista]:

    # abre la conexión y la cierra sola al salir del bloque
    with psycopg.connect(direccion) as conexion: 
        # manda la consulta SQL al servidor        
        cursor = conexion.execute("SELECT numero FROM pistas")   
        # recoge TODAS las filas de la respuesta, nos devuelve una lista de tupla (0,),etc
        filas = cursor.fetchall()                
        # tendremos que hacer un bucle sobre pistas
        lista_pistas = []
        for p in filas:
            #como son tuplas recuperamos siempre el valor 0
            lista_pistas.append(Pista(p[0]))
    #Retornamos el listado de pistas
    return lista_pistas

#funcion: trae SOLO las reservas de la misma pista cuya franja se pisa con la nueva (la misma regla que se_solapa_con, en SQL)
def cargar_reservas_que_solapan(nueva: Reserva, direccion: str) -> list[Reserva]:
    #abre conexion con la bbdd
    with psycopg.connect(direccion) as conexion:
        #mandamos una consulta 
        cursor = conexion.execute(
            """SELECT r.id, r.pista, r.fecha_inicio, r.fecha_fin 
            FROM reservas AS r
            WHERE r.pista = %s
            AND r.fecha_inicio < %s
            AND %s < r.fecha_fin""",
            (nueva.pista.numero,nueva.fecha_fin,nueva.fecha_inicio)
        )
        #si tenemos un resultado, que será una Reserva en forma de filas, hay que construirlo 
        reservas_solapan = cursor.fetchall()
        #como nos puede devolver varias hay que hacer un bucle, creamos tambien una lista donde acumulamos esas reservas
        lista_reservas_solapan = []
        #estamos recorriendo filas de SQL
        for fila in reservas_solapan:
            lista_reservas_solapan.append(
                Reserva(
                Pista(fila[1]), #pista
                [], #usuarios vacíos: estas reservas solo sirven para comprobar choques (pista y fechas) y no se vuelven a guardar
                fila[2], #fecha_inicio
                fila[3], #fecha_fin
                fila[0]) #id real de la reserva, tal como está en la BBDD (sin él, Reserva se inventaría uno nuevo)
            )
        return lista_reservas_solapan

#funcion: le pasamos como atributo una franja de inicio y fin y le devolvemos todas las reservas que pisan con esta
def cargar_reservas_en_franja(fecha_hora_inicio : datetime, fecha_hora_fin: datetime, direccion: str) -> list[Reserva]:
    #nos conectamos a la bbdd
    with psycopg.connect(direccion) as conexion:
        #ejecutamos una consulta sql para select todas las reservas de un que coincidan con la franja de la reserva. sin importar la pista
        cursor = conexion.execute(
            """SELECT r.id, r.pista, r.fecha_inicio, r.fecha_fin 
                    FROM reservas AS r
                    WHERE r.fecha_inicio < %s
                    AND %s < r.fecha_fin""",
                    #Tupla CRUZADA a propósito (fin primero, inicio después). Dos franjas se pisan si CADA UNA
                    #empieza antes de que acabe la otra (la misma regla que se_solapa_con en el dominio):
                    #   1er %s: la reserva empieza antes de que acabe la franja  → r.fecha_inicio < FIN de la franja
                    #   2º  %s: la franja empieza antes de que acabe la reserva  → INICIO de la franja < r.fecha_fin
                    #Ejemplo: franja 18:00-19:30 y reserva 17:00-18:30 → 17:00 < 19:30 y 18:00 < 18:30 → se pisan.
                    #Si se "ordenara" la tupla (inicio, fin), esa reserva no saldría y la pista parecería libre.
                    (fecha_hora_fin,fecha_hora_inicio)
                )
        #como resultado de esta una sserie de filas
        filas = cursor.fetchall()
        #creamos una lista donde acumularemos todas las reservas
        listado_reservas_solapan = []
        #Ahora tenemos que reconstruir cada una de las reservas, preparo un bucle. Usamos clase Reserva. Para los usuarios entregaremos una lista []
        for fila in filas:
            listado_reservas_solapan.append(
                Reserva(
                Pista(fila[1]),
                [],#usuarios
                fila[2],
                fila[3],
                fila[0]
            ))
        return listado_reservas_solapan

#funcion: inserta una nueva reserva
def insertar_reserva(nueva: Reserva, direccion:str) -> None:
    #abre una conexion nueva con la bbdd
    with psycopg.connect(direccion) as conexion:
        #INSERT de UNA reserva: las demás no se tocan (antes guardar_reserva borraba y reescribía todas)
        #nota: que no se solape ya lo ha decidido el dominio (crear_reserva); el orquestador solo llama aquí si dijo que sí
        #Orden por las foreign keys: primero los usuarios y la reserva, y por último los enlaces de reserva_usuarios,
        #porque cada enlace apunta a una reserva y a un usuario que ya tienen que existir
        #los usuarios: si ya existen, ON CONFLICT no hace nada
        for usuario in nueva.usuarios:
            conexion.execute(
                        "INSERT INTO usuarios (id, nombre, apellidos, rol) VALUES (%s, %s, %s, %s) ON CONFLICT (id) DO NOTHING",
                        (usuario.id,usuario.nombre,usuario.apellidos,usuario.rol)
                    )
        #la reserva (la pista va como número: la columna es INTEGER, no un objeto Pista)
        conexion.execute(
            "INSERT INTO reservas (id, pista, fecha_inicio, fecha_fin) VALUES (%s, %s, %s, %s) ON CONFLICT (id) DO NOTHING",
            (nueva.id, nueva.pista.numero, nueva.fecha_inicio,nueva.fecha_fin)
        )
        #los enlaces reserva-usuario (uno por jugador)
        for usuario in nueva.usuarios:
            conexion.execute(
                "INSERT INTO reserva_usuarios (reserva_id, usuario_id) VALUES (%s,%s)",
                (nueva.id,usuario.id)
            ) 

#Funcion:  para borrar una reserva, primero necesitamos consultar la reserva que queremos borrar para tenerla en una variable y poder mostrarla
# cuando ya tenemos la reserva procedemos a borrarla. Haciendolo de esta manera hariamos el flujo completo del endpoint 
def  cargar_reserva_por_id(id_reserva: UUID, direccion:str ) -> list[Reserva]:
    #pasos: 
    #1. abro conexion con la bbdd
    with psycopg.connect (direccion) as conexion:
    #2. hacemos un select para tomar solo la reserva de ese id y la guardamos en una variable
        cursor = conexion.execute(
        """SELECT reservas.id, reservas.pista,
        reservas.fecha_inicio, reservas.fecha_fin, 
        usuarios.id, usuarios.nombre, usuarios.apellidos, usuarios.rol
        FROM reservas
        JOIN reserva_usuarios
        ON reservas.id=reserva_usuarios.reserva_id
        JOIN usuarios
        ON reserva_usuarios.usuario_id=usuarios.id
        WHERE reservas.id = %s
        """,
        (id_reserva,))
        #Devolvemos las reservas que solo deberia ser una reserva con un id pero devuelve una tupla, tendremos una fila por cada usuario de la reserva
        #de todo lo que nos devuelve todo se repite excepto los usuarios.
        filas = cursor.fetchall()
        #primero compruebo que hay filas
        #una lista vacia entrega false
        if filas: #si tiene alguna fila, el resultado es True
            #creamos la parte común de la reserva, tomando los datos por ejemplo de la primera fila devuelta y lo metemos en una variable
            reserva_eliminar = Reserva(
                Pista(filas[0][1]),
                [],#esto es usuarios
                filas[0][2],
                filas[0][3],
                filas[0][0]
            )
            #como tiene filas, entramos en el bucle para construir el objeto usuario 
            #creo una variable sobre la que añado los usuarios y que luego agregare a reserva_eliminar
            usuarios_reserva_eliminar = []
            for fila in filas:
                usuarios_reserva_eliminar.append(
                    Usuario(
                        fila[4],
                        fila[5],
                        fila[6],
                        fila[7]
                    )
                )
            reserva_eliminar.usuarios = usuarios_reserva_eliminar
            return [reserva_eliminar]
        #si no hay ninguna reserva correspondiente filas, no entregará nada por lo que saltará a este return
        return []

#Funcion: Borrar una reserva. usaremos los datos de cargar_reserva_por_id
def borrar_reserva(id_reserva: UUID, direccion: str) -> None:
    #nos conectamos a la bbdd y le pasamos un delete pero con el orden correcto de las tablas que hay que borrar
    with psycopg.connect(direccion) as conexion:
        #ejecutamos el delete
        conexion.execute(
            """DELETE
            FROM reserva_usuarios
            WHERE reserva_id = %s
            """,
            (id_reserva, )
        )
        conexion.execute(
            """DELETE
            FROM reservas
            WHERE id = %s
            """,
            (id_reserva,)
        )