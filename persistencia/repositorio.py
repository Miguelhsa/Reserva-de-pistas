# Librería estándar para leer y escribir archivos JSON
import json
# asdict convierte un objeto dataclass (y los objetos que lleva dentro) en un diccionario
from dataclasses import asdict
# Clases del dominio, para reconstruir los objetos al cargar
from dominio.modelos import Pista, Usuario, Reserva
# datetime, para convertir las fechas de texto a fecha al cargar
from datetime import datetime
#UUID: para convertir el id guardado (texto) de vuelta a UUID
from uuid import UUID
#importamos psycopg que es para conectarnos a postges
import psycopg

"""
# FUNCIÓN: guarda la lista de reservas en un archivo JSON (reescribe el archivo entero).
def guardar_reserva(reservas: list[Reserva], ruta: str) -> None:
    # Convierte cada Reserva en diccionario (JSON no entiende objetos)
    datos = [asdict(r) for r in reservas]
    # Abre el archivo para escribir ('w' lo vacía y escribe desde cero); 'with' lo cierra solo al terminar
    with open(ruta,"w") as f:
        # Escribe la lista en el archivo; default=str convierte las fechas a texto (JSON no sabe guardar datetime)
        json.dump(datos,f,default=str)
"""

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



"""
# FUNCIÓN: lee el archivo JSON y reconstruye los objetos Reserva (el viaje inverso de guardar).
def cargar_reserva(ruta: str) -> list[Reserva]:
    # Aquí se irán acumulando las reservas ya convertidas en objetos
    lista_reservas = []
    # Intentamos leer el archivo: puede que todavía no exista (club nuevo, nadie ha reservado nunca)
    try:
        # Abre el archivo en modo lectura ("r"); 'with' lo cierra solo al terminar
        with open(ruta,"r") as f:
            # json.load devuelve DICCIONARIOS, no objetos
            reservas = json.load(f) #esto entrega una lisa con todas las reservas
            # Recorre cada reserva (cada una es un diccionario)
            for linea_reserva in reservas:
                # Lista para los usuarios de ESTA reserva
                lista_usuarios = []
                # Recorre los usuarios de esta reserva (también son diccionarios)
                for usuario in linea_reserva["usuarios"]:
                    #cada usuario hay que convertirlo a un objeto usuario
                    objeto_usuario = Usuario(usuario["id"],usuario["nombre"],usuario["apellidos"],usuario["rol"])
                    # Añade el usuario ya convertido a la lista de esta reserva
                    lista_usuarios.append(objeto_usuario)
                # Reconstruye la Reserva: Pista desde su número, la lista de usuarios y las fechas de texto a datetime y el id del texto a UUID
                lista_reservas.append(Reserva(Pista(linea_reserva["pista"]["numero"]),lista_usuarios,datetime.fromisoformat(linea_reserva["fecha_inicio"]),datetime.fromisoformat(linea_reserva["fecha_fin"]),UUID(linea_reserva["id"])))
    # Si el archivo no existe NO es un error: significa "todavía no hay reservas"
    except FileNotFoundError:
        # Devuelve la lista vacía (así el resto del sistema sigue funcionando: todo libre, la 1ª reserva se puede crear)
        return lista_reservas
    # Devuelve la lista de objetos Reserva (fuera de los for: cuando ya están todas)
    return lista_reservas
"""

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

"""
# Funcion: guardar la lista de pistas
#La dejamos comentada ya que hemos creado la otra que si hace la conexion con la bbdd
def guardar_pista(pistas: list[Pista], ruta: str) -> None:
    #convierte cada pista en un diccionario
    pistas = [asdict(p) for p in pistas]
    #Abre el archivo donde guardar ("w lo vacía y escribe desde cero); 'with' lo cierra solo al terminar")
    with open(ruta,"w") as f:
        # Escribe la lista en el archivo
        json.dump(pistas,f)
"""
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

"""
#funcion que usabamos para guarda cargar pistas desde un archivo json,
#la dejamos en legacy cuando pasamos a postgres
# FUNCION: carga el listado de pistas, entrega una lista de objetos pista
def cargar_pista(ruta: str) -> list[Pista]:
    #creo una lista vacia para añadir aqui las pistas
    lista_pistas = []
    #probamos a leer el archivo, pero no estamos seguros si existe
    try:
        #abro el archivo donde se guardan las pistas, solo en modo lectura "r"
        with open(ruta,"r") as f:
            #json.load devuelve diccionarios, no objetos
            pistas = json.load(f)#esto entrega una lista con todas las pistas
            #bucle para parar por cada pista que es un diccionario y convertirla en pista
            for p in pistas:
                #reconstruyo la pista desde su numero
                lista_pistas.append(Pista(p["numero"]))
    #Si no existe saltará un error y entrego una lista vacia
    except FileNotFoundError:
        return lista_pistas
    #Devuelvo el listado de objeto pistas
    return lista_pistas
"""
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
    