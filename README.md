# Reservas de pista — mapa vivo del proyecto

> Este README es el MAPA del proyecto. Se escribe lo primero y se va alimentando sesión a sesión.
> Rellena tú cada sección con tus palabras. Regla: macro primero, micro después.

## 1. Qué es
Sistema para gestionar reservas de pistas de Padel, usado por socios (que reservan) y admnistradores (que gestionan las pistas)

## 2. Qué sabe hacer (capacidades)
El sistema tiene varias responsabilidades: 
- Registrar un usuario
- Dar de alta una pista
- Autenticar usuario y comprobar su rol
- Consultar disponibilidad de pista
- Reservar pista (apuntando que jugadores juegan)
- Cancelar o modificar una reserva
- Avisar al jugador 24h antes de su reserva

## 3. Capas y dirección de dependencias

### Interfaz
- Hace: muestra y recibe datos
- Prohibido: realizar calculos ni validaciones

### Aplicación (casos de uso)
- Hace: coordinar cada caso de uso (reservar, dar de alta una pista, consultar disponibilidad, cancelar): carga los
  datos de la persistencia, se los pasa al dominio para que decida y guarda el resultado.
- Prohibido: decidir reglas del negocio (eso es del dominio) y saber de HTTP (eso es de la interfaz).
- Por qué es una capa propia: cualquier otra puerta (un bot, una app de terminal) llamaría a los mismos casos de uso.

### Dominio
- Hace: crear usuario, pista. cuando alguien quiere reservar una franja, mira si esa franja ya está ocupada; si lo está, NO deja reservar.
- Prohibido: comunicar con la bbdd, mostrar datos a usuario

### Persistencia (repositorio)
- Hace: comunicar con la bbdd
- Prohibido: hacer calculos, validaciones ni autenticaciones

### Flechas (dirección de dependencias)
```
interfaz  →  aplicacion  →  dominio
                  ↓            ↑
             persistencia  ────┘
```
Todas acaban en el dominio. La interfaz también importa del dominio sus moldes (`Reserva`, `Pista`) y excepciones
(`PistaNoExiste`), pero ya no toca la persistencia: todo acceso a datos pasa por la aplicación.

## 4. Carpetas
```
reservas-pistas/
├── dominio/
│   └── modelos.py        # Pista, Usuario, Reserva (id UUID) + reglas: se_solapa_con, choca_con_existentes,
│                         #   crear_reserva, crear_pista, consulta_pistas_libres, cancelar_reserva
├── persistencia/
│   ├── repositorio.py    # guardar/cargar reservas y pistas en PostgreSQL (psycopg, SQL con parámetros %s)
│   └── esquema.sql       # las 4 tablas (CREATE TABLE IF NOT EXISTS → se puede ejecutar las veces que quieras)
├── aplicacion/
│   └── orquestador.py    # casos de uso: coordina cada flujo (no decide ni habla HTTP): reservar,
│                         #   dar_de_alta_pista, consulta_disponibilidad, cancelar_reserva_orquestador
├── interfaz/
│   ├── app.py            # carga el .env (load_dotenv), crea la app y enchufa los routers
│   └── routers/
│       ├── reservas.py   # POST /reserva, GET /reserva/disponibilidad, DELETE /reserva/{id}
│       └── pistas.py     # POST /pista
├── test/                 # un archivo por capa/puerta: test_dominio, test_persistencia,
│                         #   test_endpoint_reservas, test_endpoint_pistas
├── conftest.py           # lo ejecuta pytest antes de todo: carga el .env y un fixture que vacía las tablas
│                         #   antes de CADA test (TRUNCATE)
├── compose.yaml          # PostgreSQL 17 en Docker (datos en un volumen)
├── .env.example          # plantilla de variables (DATABASE_URL, DATABASE_URL_TEST); el .env real NO se sube
├── MAPA.html             # mapa visual interactivo (flujos, dependencias, tests)
└── README.md             # este mapa
```

## 5. Dominio: los objetos
- Pista: 
Atributos, numero de pista
- Reserva:
Atributos, numero de pista, usuarios, fecha, hora de inicio y fin de reserva
- Usuarios:
Atributos, ID, nombre, apellidos, rol

## 6. Estado y siguiente paso

**Cómo arrancarlo** (con Docker Desktop encendido):
1. `cp .env.example .env` y poner usuario/clave reales (los de `compose.yaml`).
2. `docker compose up -d` → levanta PostgreSQL.
3. Crear las tablas (una vez por base de datos):
   - app: `docker compose exec -T db psql -U reservas -d reservas < persistencia/esquema.sql`
   - tests: `docker compose exec db createdb -U reservas reservas_test` y el mismo comando con `-d reservas_test`
4. App: `uv run fastapi dev interfaz/app.py` → `/docs`. Tests: `uv run pytest`.

**Hecho (4 capacidades completas, cada una con todas sus capas y tests — todo en verde sobre PostgreSQL):**
- **Reservar una franja** — `POST /reserva` → `reservar()` → `crear_reserva`, que comprueba en orden: 1º la pista existe
  (si no, excepción propia `PistaNoExiste` → **404**), 2º no se solapa (`ValueError` → **409**). Devuelve `ReservaOut` con su `id`.
- **Dar de alta una pista** — `POST /pista` → `dar_de_alta_pista()` → `crear_pista` (número repetido → 409).
- **Consultar disponibilidad** — `GET /reserva/disponibilidad?fecha_inicio=&fecha_fin=` → `consulta_pistas_libres` → `list[PistaOut]`.
- **Cancelar una reserva** — `DELETE /reserva/{id}` → `cancelar_reserva_orquestador()` → `cancelar_reserva`
  (id inexistente → 404; id sin forma de UUID → 422). El `id` es un **UUID** que genera el **dominio**.
- **Persistencia en PostgreSQL** (antes JSON). Se cambió SOLO la persistencia: las firmas de `repositorio.py` no cambiaron,
  así que dominio, orquestador y routers siguieron igual. La dirección de la BBDD llega por `Depends(get_ruta)`, que la lee
  de `os.environ["DATABASE_URL"]`; los tests la sustituyen con `dependency_overrides` por `DATABASE_URL_TEST`.

Decisiones de la base de datos:
- **Opción B (en curso): leer y escribir solo lo necesario.** `reservar` ya no carga ni reescribe todas las reservas:
  `cargar_reservas_que_solapan(nueva, dir)` trae solo las de la misma pista que se pisan (la regla de `se_solapa_con`
  traducida a SQL: `r.fecha_inicio < %s AND %s < r.fecha_fin`) e `insertar_reserva(nueva, dir)` inserta solo la nueva
  (usuarios con ON CONFLICT → reserva → enlaces, en una transacción). El dominio no cambió.
  `cancelar` también: `cargar_reserva_por_id(id, dir)` trae esa reserva con sus jugadores (lista de 0 o 1) →
  el dominio `cancelar_reserva` decide (no está → ValueError → 404) → `borrar_reserva(id, dir)` (DELETE de los
  enlaces y luego de la reserva) → se devuelve la reserva cancelada.
- `guardar_reserva` = **reemplazar todo** dentro de una **transacción** (todo o nada). Borra de lo que apunta a lo
  apuntado (`reserva_usuarios` → `reservas`) e inserta al revés. Ya no lo usa ningún caso de uso; `cargar_reserva`
  solo lo usa consultar disponibilidad (pendiente de pasar a la opción B). Ojo: nunca combinar una carga parcial con `guardar_reserva`.
- `guardar_pista` = **"asegura que existen"** (`ON CONFLICT DO NOTHING`): no puede borrar pistas a las que apuntan reservas.
- `cargar_reserva`: un JOIN de 3 tablas da una fila por jugador → se agrupan en un diccionario por `id` de reserva.
- Errores de negocio con **excepciones propias** del dominio (`PistaNoExiste`): el dominio lanza, el router traduce
  por el **tipo** (404/409). La foreign key queda como red de seguridad, no como regla.
- SQL siempre con parámetros `%s` + tupla, nunca f-strings (evita inyección SQL).
- Tests independientes: un fixture `autouse` vacía las tablas antes de cada test; cada test crea lo que necesita (p. ej. la
  pista antes de reservarla, por la foreign key).

Diseño de tablas (sigue a los modelos del dominio; una celda = un dato):
```
pistas
  numero        INTEGER    PRIMARY KEY

usuarios
  id            INTEGER    PRIMARY KEY      (como Usuario.id; pasará a UUID con el registro de usuarios)
  nombre        TEXT
  apellidos     TEXT
  rol           TEXT

reservas
  id            UUID       PRIMARY KEY      (lo genera el dominio)
  pista         INTEGER    REFERENCES pistas(numero)
  fecha_inicio  TIMESTAMP
  fecha_fin     TIMESTAMP

reserva_usuarios                            (tabla intermedia: relación MUCHOS A MUCHOS)
  reserva_id    UUID       REFERENCES reservas(id)
  usuario_id    INTEGER    REFERENCES usuarios(id)
  PRIMARY KEY (reserva_id, usuario_id)      (la misma persona no puede estar dos veces en la misma reserva)
```
*Por qué una tabla intermedia:* una reserva tiene varios usuarios y un usuario está en varias reservas; una lista dentro
de una celda impediría buscar «las reservas de Miguel», que la BBDD vigile que el usuario existe, y quitar a uno fácilmente.

**Siguiente:**
- **Opción B, lo que falta:** consultar disponibilidad cargando solo las reservas de la franja pedida. Cuando nadie use `guardar_reserva` ni `cargar_reserva`, se pueden borrar.

**Ideas para después:**
- «Mis reservas»: el socio, identificado, ve su listado (pista + fecha/hora) y elige cuál cancelar → depende de
  **registrar usuarios**.
- Con base de datos real: cargar solo las reservas de la franja consultada (filtro en persistencia).
- Avisar 24 h antes (tarea programada).

Flujo: cada pieza nueva va en su rama + Pull Request, con sus tests.
