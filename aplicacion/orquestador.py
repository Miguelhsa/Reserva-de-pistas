# Persistencia: cargar y guardar reservas y pistas en la BBDD (PostgreSQL)
from persistencia.repositorio import cargar_reserva, guardar_reserva, cargar_pista, guardar_pista, insertar_reserva, cargar_reservas_que_solapan
#Dominio importo lo necesario para realizar la orquestacion
from dominio.modelos import crear_reserva, Reserva, Pista, crear_pista, consulta_pistas_libres, cancelar_reserva
# Importa datetime para representar fechas con hora (inicio y fin de cada reserva)  
from datetime import datetime
#Usamos como tipo UUID
from uuid import UUID


# FUNCIÓN (orquestador): coordina el flujo de reservar: cargar -> decidir -> guardar. Ella no decide ni guarda nada.
def reservar(nueva: Reserva, ruta: str) -> None:
    #Pasos: cargar SOLO lo necesario -> el dominio decide -> insertar SOLO la nueva (opción B: nunca toca las demás)
    #1. carga SOLO las reservas de la misma pista que se pisan con la nueva (no todas las del club)
    lista_reservas_pisan = cargar_reservas_que_solapan(nueva,ruta)
    #2. carga las pistas del club (el dominio necesita saber si la de la reserva existe)
    lista_pistas = cargar_pista(ruta)
    #3. el dominio decide: 1º que la pista exista (si no, PistaNoExiste -> 404), 2º que no choque (si no, ValueError -> 409)
    #   el orquestador NO comprueba nada por su cuenta: solo coordina; si hay error, sube solo hasta el router
    reserva_crear = crear_reserva(nueva,lista_reservas_pisan,lista_pistas)
    #4. inserta SOLO la nueva. Ojo: con guardar_reserva (borra TODAS y reescribe la lista) y esta lista corta,
    #   se perderían todas las reservas del club menos las que se pisan. Cargar poco obliga a escribir poco.
    insertar_reserva(reserva_crear,ruta)

#Funcion (orquestador): coordina la creacion de una pista
def dar_de_alta_pista(nueva: Pista,ruta:str) -> Pista:
    #cargar las pistas existentes y guardarlas en una variable
    pistas_existentes = cargar_pista(ruta)
    #lanzar crear pista que pasa por el listado de pistas existentes
    #si la pista existe --> error, si no existe, la crea y la guarda en la lista
    crear_pista(nueva,pistas_existentes) #retorna la pista creada
    #guardar: paso la lista de pistas ya actualizada a guardar_pista, para que quede escrita en el archivo
    guardar_pista(pistas_existentes,ruta)
    #return: devuelvo la pista nueva a quien me llamó (el router)
    return nueva

#Funcion (orquestador): coordina la consulta de las pistas libres que hay según la fecha inicio y fin de 
#una solicitud. Entregará una lista de pistas libres
#Pasos: cargar las pistas, cargar las reservas, llamar a consulta_pistas_libres
def consulta_disponibilidad(fecha_inicio: datetime, fecha_fin: datetime, ruta_reservas: str, ruta_pistas:str) -> list[Pista]: 
    #Paso 1: cargar las pistas y guardarlas en una variable. Para ello llamamos a cargar_pista
    lista_pistas = cargar_pista(ruta_pistas)
    #Paso 2: Cargar las reservas
    lista_reservas = cargar_reserva(ruta_reservas)
    #Llamamos a consultar_pistas_libres y le pasamos los parámetros necesarios
    return consulta_pistas_libres(lista_pistas,fecha_inicio,fecha_fin,lista_reservas)

#Funcion (orquestador): coordina la eliminacion de la reserva
#Necesita cargar las reservas, pasarselas a la funcion cancelar_reserva
def cancelar_reserva_orquestador(ruta:str,id_reserva:UUID) -> Reserva:
    #Pasos:
    #1. llamamos a reservas para obtener el listado que metemos en una variable
    listado_reservas = cargar_reserva(ruta)
    #2. llamamos a cancelar reservas y le pasamos el listado. Devuelve la reserva eliminada
    reserva_borrada = cancelar_reserva(id_reserva,listado_reservas)
    #3. con cancelar_reserva hemos quitado de la lista de reservas a reserva, pero hay que guarda
    #el nuevo listado 
    guardar_reserva(listado_reservas,ruta)
    #4. retornamos la reserva borrada
    return reserva_borrada

