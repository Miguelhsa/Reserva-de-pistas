# Clases del dominio, para reconstruir los objetos al cargar
from dominio.modelos import Pista, Usuario, Reserva
#importamos psycopg que es para conectarnos a postges
import psycopg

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
    