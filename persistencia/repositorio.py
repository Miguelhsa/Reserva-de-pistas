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


# FUNCIÓN: guarda la lista de reservas en un archivo JSON (reescribe el archivo entero).
def guardar_reserva(reservas: list[Reserva], ruta: str) -> None:
    # Convierte cada Reserva en diccionario (JSON no entiende objetos)
    datos = [asdict(r) for r in reservas]
    # Abre el archivo para escribir ('w' lo vacía y escribe desde cero); 'with' lo cierra solo al terminar
    with open(ruta,"w") as f:
        # Escribe la lista en el archivo; default=str convierte las fechas a texto (JSON no sabe guardar datetime)
        json.dump(datos,f,default=str)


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
    