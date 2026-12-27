# Progreso — Reservas de pista

Bitácora del proyecto. Se actualiza al final de cada sesión. El mapa (arquitectura, objetos)
vive en `README.md`; aquí va el "por dónde vamos".

## Estado actual

- **Proyecto:** motor de reservas de pista de pádel. Backend por capas (interfaz / dominio / persistencia).
- **Regla de negocio central:** una franja de una pista no se puede reservar dos veces (no solapar).
- **Fase:** DOMINIO completo (modelos, regla `se_solapa_con` + `choca_con_existentes`, `crear_reserva`) y PERSISTENCIA completa (`guardar` + `cargar` a JSON en `persistencia/repositorio.py`), verificada con round-trip (guardar → cargar → `==` da True). Fase 0 hecha.
- **Última sesión:** 2026-12-02.
- **Repo:** github.com/Miguelhsa/Reserva-de-pistas (rama `main`). `crear_reserva` fusionada por PR.
- **Flujo de trabajo:** en equipo — rama de feature + Pull Request para cada cosa nueva (no picar directo en `main`).
- **Persistencia:** FUSIONADA por PR (guardar + cargar en persistencia/repositorio.py).
- **Atar al flujo: HECHO** — `reservar(nueva, ruta)` en `interfaz/app.py` coordina `cargar` → `crear_reserva` → `guardar`. `crear_reserva` quedó PURA (el dominio no toca archivos). Probado end-to-end (la que cabe se añade; la que choca lanza ValueError y no se guarda). PR de `feature/flujo-reservar` — verificar al retomar si está fusionado.
- **Tests: ESTRENADOS** — pytest configurado (Fase 0 ampliada: `uv add --dev pytest`, carpeta `test/`, `conftest.py` vacío en la raíz para el path) y **3 tests del dominio escritos por él**, pasando (`3 passed`), fusionados a `main` por PR #5. Flujo de equipo pilotado casi en solitario.
- **INTERFAZ web — primer endpoint HECHO y FUSIONADO a `main` (2026-10-04):** `interfaz/app.py` (cableado: `FastAPI()` +
  `include_router`), `interfaz/orquestador.py` (`reservar`), `interfaz/routers/reservas.py` (moldes `UsuarioIn`/`ReservaIn` +
  `POST /reserva` → `solicitar_reserva`). Flujo completo: recibe → traduce a `Reserva` del dominio → `reservar()` → contesta;
  si la franja choca, `except ValueError` → `raise HTTPException(409)`. Probado por `/docs`: 1er envío guarda, 2º idéntico → 409.
  Arranque: `uv run fastapi dev interfaz/app.py`. `__init__.py` añadidos en `interfaz/` y `interfaz/routers/`.
- **MOLDE DE SALIDA — HECHO y FUSIONADO a `main` (2026-10-10, rama `feature/molde-salida`):** `UsuarioOut(nombre, apellidos)` +
  `ReservaOut(pista: int, usuarios: list[UsuarioOut], fecha_inicio, fecha_fin)`; el router traduce dominio → `ReservaOut` al
  salir (simétrico a la entrada) y el decorador lleva `response_model=ReservaOut`. La respuesta ya NO expone `id` ni `rol`.
  Probado con un set de 8 casos manuales en `/docs` (200 libre, 409 idéntica/parcial/contenida, 200 pegada, 200 otra pista,
  422 tipo incorrecto, 422 campo que falta) — todos correctos.
- **README al día** (secciones 4 Carpetas y 6 Estado/siguiente paso).
- **TESTS DEL ENDPOINT — HECHOS Y FUSIONADOS (2026-10-21, rama `feature/test-endpoint` → PR → merge):**
  - El endpoint pide la ruta con `ruta: str = Depends(get_ruta)` (`get_ruta()` en `routers/reservas.py`).
  - `test/test_endpoint.py`: `RUTA_PRUEBA = "test_reservas.json"`, `get_ruta_test()`, `cliente = TestClient(app)`, y 3 tests
    INDEPENDIENTES (cada uno: `guardar([], RUTA_PRUEBA)` → `dependency_overrides[get_ruta] = get_ruta_test` → POSTs →
    asserts → `.clear()`): reserva libre → 200 + `respuesta_esperada` (sin id/rol); reserva pegada (19:30) → 200;
    reserva que solapa → 409 + `{"detail": "Esa franja ya esta reservada"}`. `reservas.json` real verificado intacto.
  - `.gitignore`: `practicas/` y `test_reservas.json`. Ejercicio aparte de Depends en `practicas/` (local, no versionado).
- **Pendientes pequeños de tests: HECHOS** (rama `feature/limpieza-tests`, mergeada): `respuesta`, `respuesta_previa`,
  `respuesta_esperada`, `test_reserva_libre_se_acepta`; 200 del POST de preparación comprobado; basura de pista 0 borrada.
- **NUEVA CAPACIDAD EN CURSO: "dar de alta una pista"** (rama `feature/alta-pista`, sin commitear). Decidido por él:
  primero alta de pista (para practicar el ciclo completo) y DESPUÉS "consultar disponibilidad" (que necesita la lista de
  pistas del club). Cancelar queda para más tarde (requiere decidir cómo identificar una reserva: pista+inicio o un `id`).
  - Regla de negocio: no se puede dar de alta una pista con un número que ya existe → `ValueError` → (409 en la API).
  - Dominio HECHO: `crear_pista(nueva: Pista, existentes: list[Pista]) -> Pista` (bucle comparando `.numero`, `append` FUERA
    del bucle, devuelve la nueva). Tests en `test_dominio.py`: número nuevo (`assert nueva in existentes`) y repetido
    (`pytest.raises`). 8 passed.
  - Dominio mergeado a `main` (PR). Rama actual: `feature/persistencia-pistas` (sin commitear).
  - Renombradas `guardar`/`cargar` → `guardar_reserva`/`cargar_reserva` (en repositorio, orquestador y test_endpoint).
  - Persistencia de pistas HECHA en `repositorio.py`: `guardar_pista` (lista → `[asdict(p) for p in ...]` → JSON) y
    `cargar_pista` (JSON → `Pista(p["numero"])`). Round-trip verificado en el REPL (`existentes == cargadas` → True).
  - Pendiente pequeño: nombres en plural (`pista` es una lista en las dos funciones), tipar parámetros (`ruta: str`,
    `list[Pista]`), errata "parar"→"pasar"; borrar `prueba_pistas.json`; revisar `RUTA_RESERVAS = "test_pistas.json"` en
    test_endpoint (nombre confuso).
  - TEST DE PERSISTENCIA HECHO (2026-10-31, sin commitear): `test/test_persistencia.py` →
    `test_pistas_guardadas_se_cargan_iguales` (prepara `pistas_originales` = 2 `Pista` dentro del test → `guardar_pista` →
    `assert pistas_originales == cargar_pista(RUTA_PRUEBA)` → limpia con `guardar_pista([])`). `RUTA_PRUEBA =
    "test_persistencia.json"` (en `.gitignore`). Todos los tests en verde.
  - MAPA VISUAL del proyecto: https://claude.ai/artifact/FPir8t3bkExdpTraSoP7nd (copia en `MAPA.html`). Se actualiza con cada pieza.
  - Rama `feature/persistencia-pistas` MERGEADA (PR #11). Rama actual: `feature/orquestador-pista` (sin commitear).
  - ORQUESTADOR DE PISTAS EN OBRA (`interfaz/orquestador.py`): decidió ÉL que vive en la interfaz y en el MISMO archivo que
    `reservar()` (flujos centralizados; YAGNI partirlo). Firma tipada: `dar_de_alta_pista(nueva: Pista, ruta: str) -> Pista`
    (devuelve la pista para que el router conteste). Imports al día (`cargar_pista`, `guardar_pista`, `Pista`, `crear_pista`).
    Plan en comentarios (líneas 23-27): cargar → crear_pista (error si repetida / añade a la lista) → guardar_pista → return
    de la pista nueva. Cuerpo aún con los comentarios solo.
  - ORQUESTADOR DE PISTAS ESCRITO (2026-11-01, sin commitear): `pistas_existentes = cargar_pista(ruta)` →
    `crear_pista(nueva, pistas_existentes)` → `guardar_pista(pistas_existentes, ruta)` → `return nueva`, cada línea bajo su
    comentario. Sin test propio: decidió (B) probarlo vía test del endpoint, como `reservar()` (sus piezas ya tienen tests).
  - TIPADO: el mentor tipó (a petición suya) TODAS las firmas del proyecto; `guardar_pista(pistas: list[Pista], ...)`
    en plural. 9 tests en verde. Regla nueva en CLAUDE.md: pedirle el tipado en cada revisión.
  - ROUTER `/pista` HECHO (2026-11-02): `interfaz/routers/pistas.py` (plural, como `reservas.py`) con `PistaIn`/`PistaOut`,
    `get_ruta_pistas()` + `ruta: str = Depends(get_ruta_pistas)`, `POST /pista` → `solicitar_crear_pista` (traduce
    `nueva_pista.numero` → `Pista`, `try` orquestador, `except ValueError` → 409, traduce a `PistaOut`). Enchufado en `app.py`.
    Probado por él en `/docs`: 200 / 409 / 422. Override de `get_ruta_pistas` verificado (no toca `pistas.json` real).
  - `cargar_pista`: si el archivo no existe → `except FileNotFoundError: return lista_pistas` (lista vacía). Decidido por él
    que va en persistencia (única capa que sabe de archivos). `pistas.json` en `.gitignore`.
  - PR #12 mergeado. Rama actual: `feature/tests-pistas` (sin commitear).
  - TESTS DEL ENDPOINT DE PISTAS EN OBRA (2026-11-07): decidió ÉL archivo nuevo `test/test_endpoint_pistas.py` (un archivo
    de tests por puerta) y renombró el viejo a `test_endpoint_reservas.py`. Cabecera HECHA y comentada: imports
    (`TestClient`, `app`, `get_ruta_pistas`, `guardar_pista`), `cliente = TestClient(app)`, `RUTA_TEST_PISTAS =
    "test_pistas.json"` (en `.gitignore`), `get_ruta_pistas_test() -> str`. Escribió él en un comentario el aviso en el
    orden correcto: `app.dependency_overrides[get_ruta_pistas] = get_ruta_pistas_test`. Plan de 3 casos en comentarios.
  - TESTS DEL ENDPOINT DE PISTAS HECHOS (2026-11-07): `test_creacion_pista` (200 + cuerpo), `test_error_pista_repetida`
    (vacía el archivo y crea la pista ÉL MISMO antes del POST que prueba → 409 + detail), `test_error_valor_str` (→ 422).
    Verificado: el caso 2 pasa solo y sin archivo; los 3 pasan en orden inverso. Suite: 12 en verde. PR #13 mergeado por él.
  - ⭐ CAPACIDAD «DAR DE ALTA UNA PISTA» COMPLETA (dominio + persistencia + orquestador + router + tests).
  - Mejoras opcionales pendientes (decide él): `assert` del POST de preparación del caso 2; `pista_test` → `PISTA_TEST`.
  - NUEVA CAPACIDAD «CONSULTAR DISPONIBILIDAD» (rama `feature/consultar-disponibilidad`, sin commitear) — diseño razonado
    por él: el socio da una franja (inicio, fin) y recibe las pistas libres; todas las pistas iguales (YAGNI). Puerta = GET
    con query params (solo lee). Datos: pistas.json (TODAS) + reservas.json (ocupadas) → libres = todas − ocupadas.
    Regla en el DOMINIO.
  - REGLA HECHA en `dominio/modelos.py`: `consulta_pistas_libres(pistas_club: list[Pista], fecha_inicio: datetime,
    fecha_fin: datetime, reservas_existentes: list[Reserva]) -> list[Pista]`: por cada pista monta una `Reserva`
    hipotética (pista, [], inicio, fin) y si `not choca_con_existentes(...)` → `append(pista)`. Probada a mano (mentor):
    18-19:30 con pista 1 reservada → [2, 3]; franja pegada 19:30-21 → [1, 2, 3]; club vacío → [].
  - Mejora futura anotada (idea suya): con BBDD real, cargar solo las reservas de la franja (filtro en PERSISTENCIA:
    nueva función del repositorio); la regla del dominio no cambiaría.
  - TESTS DE LA REGLA HECHOS (2026-11-09) en `test_dominio.py`, uno por caso (decidido por él, para localizar el fallo):
    `test_pista_reservada_no_aparece_libre` (incluye el límite de franja pegada), `test_franja_ocupada_en_todas_no_devuelve_ninguna`,
    `test_franja_sin_reservas_devuelve_todas`. Datos compartidos como constantes (`PISTAS_CLUB`, `RESERVAS_EXISTENTES`, franjas).
    Suite: 15 en verde.
  - PR #14 (regla + tests) mergeado. Rama actual: `feature/orquestador-disponibilidad` (sin commitear).
  - ORQUESTADOR HECHO (2026-11-09) en `interfaz/orquestador.py`: `consulta_disponibilidad(fecha_inicio: datetime,
    fecha_fin: datetime, ruta_reservas: str, ruta_pistas: str) -> list[Pista]` → `cargar_pista` + `cargar_reserva` →
    `return consulta_pistas_libres(...)`. No guarda nada (solo lee, como el GET). Dos rutas porque son dos archivos.
  - `cargar_reserva`: ahora `except FileNotFoundError: return lista_reservas` (club sin reservas → todo libre; arregla
    también la 1ª reserva de un club nuevo, que antes daba 500). Verificado (mentor): sin reservas.json → todas libres.
  - Pendiente pequeño: comentarios del orquestador (plan sin "devolver"; paso 3/4 sin numerar).
  - ROUTER HECHO (2026-11-09): decidió ÉL que vive en `routers/reservas.py` («disponibilidad para reservar»; se le propuso
    /pista/disponibles por criterio de recurso y mantuvo su decisión con motivo). `GET /reserva/disponibilidad?fecha_inicio=&
    fecha_fin=` → `disponibilidad(fecha_inicio: datetime, fecha_fin: datetime, ruta_reservas = Depends(get_ruta), ruta_pistas
    = Depends(get_ruta_pistas)) -> list[PistaOut]`; reutiliza `PistaOut` y `get_ruta_pistas` importados de `routers/pistas.py`;
    traduce cada `Pista` → `PistaOut(numero=pista.numero)`. Probado por él en /docs.
  - PR #15 (orquestador + router GET + cargar_reserva) mergeado por él; `main` al día.
  - TEST DEL ENDPOINT HECHO (2026-11-11) en `test_endpoint_reservas.py` (decidido: tests junto a su router):
    `test_consulta_disponibilidad_pistas` → vacía test_reservas.json, guarda [Pista(1), Pista(2)] en test_pistas.json, DOS
    overrides (`get_ruta`→`get_ruta_test`, `get_ruta_pistas`→`get_ruta_test_pistas`), crea por POST una reserva en la pista 1
    18:00-19:30 (y comprueba su 200), GET con `params={"fecha_inicio": ..., "fecha_fin": ...}` → 200 y `[{"numero": 2}]`.
    Suite: 16 en verde (también aislado y sin archivos).
  - ⭐ CAPACIDAD «CONSULTAR DISPONIBILIDAD» COMPLETA (regla + 3 tests, orquestador, GET, test del endpoint).
  - PR #16 (tests disponibilidad) mergeado; `main` al día. Pendiente: borrar la rama local `feature/tests-disponibilidad` (`git branch -d`).
  - NUEVA CAPACIDAD: CANCELAR RESERVA (rama `feature/cancelar-reserva`, sin commitear). Elegida por él «para terminar
    con todo el tema de reservas». Modificar, después (≈ cancelar + crear). Diseño (en README §6), decidido por él:
    · Identificador: `id` UUID que genera el DOMINIO (`id: UUID = field(default_factory=uuid4)`, último campo de `Reserva`).
    · Puerta: `DELETE /reserva/{id}` (path param) → 404 si no existe.
  - HECHO (2026-11-14): `id` en `Reserva` (verificado: cada reserva nace con uno distinto); `cargar_reserva` reconstruye
    con `UUID(linea_reserva["id"])` (round-trip conserva el id); `guardar_reserva` ya lo guardaba (asdict + default=str).
    Regla `cancelar_reserva(id_reserva: UUID, reservas_existentes: list[Reserva]) -> Reserva` (remove + return; raise
    ValueError FUERA del for). 2 tests: `test_cancelar_reserva`, `test_cancelar_reserva_no_hay_reserva_a_eliminar`
    (uuid4 + pytest.raises + len==2). Suite: 18 en verde.
  - PR #17 mergeado. `reservas.json` real vaciado (`[]`). Rama actual: `feature/orquestador-cancelar` (sin commitear).
  - ORQUESTADOR HECHO (2026-11-15): `cancelar_reserva_orquestador(ruta: str, id_reserva: UUID) -> Reserva`: cargar →
    `reserva_borrada = cancelar_reserva(...)` → `guardar_reserva(...)` → `return reserva_borrada`. Verificado (mentor): el
    archivo queda sin la reserva y conserva el id de las demás; id inexistente → ValueError y archivo intacto.
  - `ReservaOut` con `id: UUID` + `id=reserva_nueva_guardar.id` en `solicitar_reserva`. Test `test_reserva_libre_se_acepta`
    adaptado: `respuesta_json.pop("id")` y compara el resto. 18 en verde.
  - Pendiente pequeño: en ese test cambiar `isinstance(id, str)` por `UUID(id_reserva)` (comprueba forma de UUID) y renombrar
    `id` → `id_reserva`.
  - ENDPOINT HECHO (2026-11-15): `DELETE /reserva/{id_reserva}` → `solicitar_cancelar_reserva(id_reserva: UUID, ruta_reservas
    = Depends(get_ruta)) -> ReservaOut`: try orquestador → except ValueError → 404; traduce a `ReservaOut` (pista.numero,
    UsuarioOut con nombre=, id). Verificado: existe → 200 y se borra del archivo; otra vez → 404; inexistente → 404;
    «hola» → 422. Pendiente pequeño: sacar la traducción y el return FUERA del try; comentario del for.
  - TESTS DEL DELETE HECHOS (2026-11-18) en `test_endpoint_reservas.py`: `test_cancelar_reserva_200` (POST de preparación →
    `respuesta.json()["id"]` → `cliente.delete(f"/reserva/{id}")` → 200), `test_cancelar_reserva_404` (uuid4 → 404 + assert
    del MENSAJE para que sea nuestro 404 y no el "Not Found" de ruta mal escrita), `test_cancelar_reserva_422` ("valor_incorrecto"
    → 422). Comentarios repasados por el mentor. Suite: 21 en verde.
  - ⭐ CAPACIDAD «CANCELAR RESERVA» COMPLETA (id UUID + regla + persistencia + orquestador + DELETE + tests).
  - Pendientes pequeños: sacar traducción y return FUERA del try en `solicitar_cancelar_reserva`; renombrar
    `respuesta_esperada` (respuesta real) en tests 404/422; en el test del 200 se puede añadir un 2º DELETE → 404 (prueba
    que se borró de verdad); en `test_reserva_libre_se_acepta`, `isinstance(id, str)` → `UUID(id_reserva)`.
  - PR #18 mergeado; ramas locales viejas borradas; solo `main`, al día. (Se corrigió un `git push -u origin main` → se sube la rama de trabajo, nunca main.)
  - ⭐ BASE DE DATOS POSTGRESQL EN CURSO (rama `feature/postgres`). Decisiones suyas: PostgreSQL (no SQLite) con Docker;
    opción A primero (mantener las 4 firmas del repositorio = contrato; «guardar» = reemplazar todo en una transacción) y
    opción B después (contrato eficiente: insertar una, borrar por id, filtrar por fechas en la BBDD).
    · DISEÑO (README §6): pistas(numero PK), usuarios(id INTEGER PK, nombre, apellidos, rol), reservas(id UUID PK, pista →
      pistas, fecha_inicio, fecha_fin TIMESTAMP), reserva_usuarios(reserva_id → reservas, usuario_id → usuarios,
      PK(reserva_id, usuario_id)) — tabla intermedia por la relación muchos-a-muchos.
    · MONTADO: `compose.yaml` (postgres:17, usuario/clave/bd = reservas, puerto 5432, volumen datos_postgres);
      `uv add "psycopg[binary]"`; `persistencia/esquema.sql` (4× CREATE TABLE IF NOT EXISTS, en orden por las FK),
      ejecutado con `docker compose exec -T db psql -U reservas -d reservas < persistencia/esquema.sql`; `\dt` muestra
      las 4 tablas. Commit `9b25ba3`.
    · CAMBIADO: `cargar_pista` lee de PostgreSQL (`with psycopg.connect(...)` → `SELECT numero FROM pistas` → `fetchall()`
      lista de tuplas → `Pista(fila[0])`). Probado con pistas 1 y 2 insertadas por psql.
    · Pendientes pequeños: borrar la constante `DIRECCION` (copiada del ejemplo de biblioteca) y renombrar el parámetro
      `DIRECCION` → `direccion`; ANTES DEL PR borrar la versión JSON aparcada entre comillas triples (git la conserva).
  - `guardar_pista` HECHA (2026-11-28): «guardar» ya no es borrar+reinsertar (DELETE FROM pistas fallaría por la FK de
    reservas → PostgreSQL protege la coherencia); ahora es «asegura que existen»: por cada pista
    `INSERT INTO pistas (numero) VALUES (%s) ON CONFLICT (numero) DO NOTHING` con `(pista.numero,)`. Probada.
    Constante DIRECCION borrada y parámetro `direccion` en minúscula.
  - `cargar_reserva` HECHA (2026-12-02): JOIN de 3 tablas → dict `reservas_por_id` (crea la Reserva con `Pista(fila[1])`
    solo la 1ª vez que ve el id; en cada fila añade su Usuario) → `return list(reservas_por_id.values())`; parámetro
    `direccion`. Probada: 1 Reserva con 3 usuarios. Nota: con JOIN, una reserva sin jugadores no se cargaría (→ LEFT JOIN si
    algún día hace falta).
  - `guardar_reserva` HECHA (2026-12-02): en UNA transacción (`with psycopg.connect`): DELETE reserva_usuarios → DELETE
    reservas → por cada reserva: usuarios con ON CONFLICT (id) DO NOTHING (bucle anidado), INSERT reserva con
    `reserva.pista.numero`, y en un 2º bucle los enlaces (reserva.id, usuario.id) DESPUÉS de insertar la reserva.
    Probada con ida y vuelta: `cargar_reserva(d) == [r]` → True. ⭐ LAS 4 FUNCIONES DEL REPOSITORIO EN POSTGRESQL.
    Remates: aparcar la guardar_reserva JSON (línea 16, sigue activa) y erratas de comentarios.
  - CONECTAR LA APP Y LOS TESTS — EN CURSO (2026-12-02). Decidido por él: la dirección (lleva usuario/clave) vive en
    VARIABLES DE ENTORNO. Hecho: `.env` (gitignored) con `DATABASE_URL=…/reservas` y `DATABASE_URL_TEST=…/reservas_test`;
    `.env.example` (sin claves, sí se sube); `uv add python-dotenv`. Entendido: `load_dotenv()` copia el .env a
    `os.environ` (variables de entorno del programa, como un dict) y va UNA vez en el punto de entrada (`interfaz/app.py`,
    antes de importar los routers); se importa `from dotenv import load_dotenv`.
  - SIGUIENTE: (1) `load_dotenv()` en app.py; (2) `get_ruta()` y `get_ruta_pistas()` → `return os.environ["DATABASE_URL"]`
    (import os) y borrar RUTA_RESERVAS/RUTA_PISTAS — las dos devuelven ya la misma dirección (misma BBDD, tablas distintas);
    no unificarlas aún (opción A). (3) Crear la BBDD `reservas_test` en el contenedor y aplicarle `esquema.sql`; los
    `get_ruta_test*` de los tests devuelven `os.environ["DATABASE_URL_TEST"]` (los tests también necesitan load_dotenv).
    (4) Reset de tests: `guardar_pista([])` ya NO vacía (ON CONFLICT) → decidir cómo vaciar pistas (orden: reservas antes);
    los POST de reserva necesitan que exista la pista (FK). (5) Ejecutar los 21 tests contra Postgres. Luego: borrar código
    JSON aparcado, PR, opción B.
  - Capacidades pendientes para después: modificar reserva (PUT /reserva/{id}), «consultar mis reservas», registrar usuario,
    aviso 24 h.
  - Ideas apuntadas: «consultar mis reservas» (siguiente capacidad tras cancelar; filtrar «las mías» de verdad requiere
    registro de usuarios).

## Bitácora

### 2026-09-13 — Elección de proyecto y arquitectura macro
- Hecho: elegido el proyecto (pista deportiva, la opción más limpia para aprender). Razonó él la
  arquitectura macro: 7 capacidades, 3 capas con su hace/prohibido, y la dirección de dependencias
  (interfaz → dominio ← persistencia).
- Atascos: confundir capacidades con objetos; flujo de datos con dirección de dependencias.

### 2026-09-16 / 17 — README como mapa vivo (secciones 1-5)
- Hecho: rellenó el README entero — qué es (+para quién), capacidades, capas (hace/prohibido),
  flechas, carpetas (una por capa, nombradas por rol) y objetos (Pista, Reserva como franja
  fecha+inicio+fin, Usuario con rol y sin filtrar la BBDD).
- Atascos: reincidió en mezclar "qué hace" con "con qué está hecho"; se re-explicó el flujo vs
  dependencia con el ejemplo del viaje de una reserva → lo entendió.

### 2026-09-18 — Fase 0: higiene de proyecto
- Hecho: `uv init` (pyproject, .python-version), `.gitignore` (ignora .venv, cachés, .env, .DS_Store),
  `git init`, config de identidad de git, primer commit (`b6568ea`) y push a GitHub.
- Atascos: licencia de Xcode sin aceptar (git no arrancaba); identidad de git sin configurar (falló el
  primer commit); `index.lock` suelto; rama `master` vs `main` al hacer push. Todo resuelto.

### 2026-09-20 — Dominio: modelos y la regla de solapamiento
- Hecho (modelos): `dominio/modelos.py` con las 3 dataclasses tipadas. Reserva compone `Pista` + `list[Usuario]` y la franja con dos `datetime`. Probado en REPL (composición navegable). `.venv` creado con `uv run`.
- Hecho (regla): método `Reserva.se_solapa_con(otra)` en una línea — `return misma_pista and inicio_self < fin_otra and inicio_otra < fin_self`. Probado: True cuando chocan, False cuando no.
- Atascos: el solapamiento costó (creía que bastaba una comparación; hacían falta las DOS con `and`); se lió con ifs/return antes de ver que se devuelve la condición directa. Resuelto.

### 2026-09-23 — Pieza 2 de la regla + primer Pull Request
- Hecho: función `choca_con_existentes(nueva, existentes)` en `dominio/modelos.py` — bucle `for` sobre la lista, `if nueva.se_solapa_con(existente): return True`, y `return False` al final. Probada en REPL.
- Flujo de equipo estrenado y completado: rama `feature/...` -> commit -> push -> Pull Request -> review (Files changed) -> merge -> borrar rama -> sync local (`switch main`, `pull`, `branch -d`).
- Atascos: arranque de sesión abrumado (se le juntaron git + diseño a la vez); bug de sangría (el `return False` dentro del `for` en vez de fuera) — lo cazó él solo.

### 2026-09-24 — crear_reserva + 2º Pull Request (casi solo)
- Hecho: `crear_reserva(nueva, existentes)` — `raise ValueError` si choca, si no `append` + `return nueva`. Pulida (sin `is True`) y probada. Fusionada por PR pilotado casi en solitario.

### 2026-09-26 — Persistencia: guardar (serializar a JSON)
- Hecho: capa `persistencia/repositorio.py`. `guardar(reservas, ruta)`: `asdict` a cada reserva -> `json.dump` al archivo con `default=str` (truco para los datetime). Crea `reservas.json` (al `.gitignore`: dato, no código).
- Aprendió: serializar; `asdict`; `datetime` no es JSON-serializable; `dump` (archivo) vs `dumps` (texto); list comprehension.

### 2026-09-30 — Persistencia: cargar (deserializar) — lo más difícil
- Hecho: `cargar(ruta)`: `json.load` (lista de dicts) -> bucle -> reconstruir a mano cada objeto (`Pista` desde el dict, `Usuario`s en bucle, fechas con `datetime.fromisoformat`). Verificado con round-trip (`==` da True).
- Costó (varias vueltas): json devuelve DICTS, no objetos (acceso `["clave"]`, no `.atributo`); reconstruir lo anidado; la pista es un dict único (no lista), los usuarios sí lista; la sangría del `return`. Perseveró y lo sacó.

### 2026-10-01 — Atar la persistencia al flujo
- Hecho: `interfaz/app.py` con `reservar(nueva, ruta)`: coordina `cargar` → `crear_reserva` → `guardar`. Probado end-to-end (la que cabe se añade; la que choca lanza ValueError y no se guarda).
- Diseño: entendió que el front y el coordinador son papeles distintos del "borde"; `reservar` se quedó en interfaz por YAGNI (sin capa `aplicacion` aparte). Tendía a guardar solo la reserva nueva en vez de la lista completa; corregido.

### 2026-10-03 — Primeros tests con pytest + 5º Pull Request
- Hecho: puso pytest en el proyecto (`uv add --dev pytest`, carpeta `test/`, y `conftest.py` **vacío en la raíz** para que pytest tenga la raíz en el path). Escribió **3 tests** en `test/test_dominio.py`: (1) dos reservas que se pisan → `se_solapa_con` True; (2) dos pegadas (una acaba a las 21:00, otra empieza a las 21:00) → False (con `assert not`); (3) `crear_reserva` contra una lista con un choque → `with pytest.raises(ValueError)`. `3 passed`. Fusionado a `main` por PR #5.
- Aprendió: para qué sirven los tests; un test necesita cubrir el caso positivo Y el negativo (una función que devolviera siempre True pasaría el primero); el caso límite de franjas pegadas; `assert` / `assert not`; `pytest.raises` para comprobar que algo lanza una excepción; los tests crecen CON el proyecto, no al final.
- Petición registrada en el CLAUDE.md general: incluir SIEMPRE pytest desde el inicio en cada proyecto.
- Atascos: casi ninguno — pilotó el PR (push, abrir PR, merge, sync) casi solo; solo preguntó la sintaxis de `git push -u origin <rama>` y recordar que el `switch main` + `pull` es el ÚLTIMO paso (tras el merge en GitHub), no antes.

### 2026-10-03 (tarde) — Arranca la INTERFAZ web (FastAPI): diseño + molde de entrada
- Hecho: eligió el primer endpoint — POST de reserva que llama a `reservar()` (no a `crear_reserva`, porque esa no guarda).
  Al principio propuso "crear usuario"; se reconsideró porque esa capacidad no tiene dominio ni persistencia aún (la API es
  el camarero: solo lleva pedidos a una cocina que exista). Diseñó el árbol de `interfaz/`: `app.py` (cableado),
  `orquestador.py` (`reservar`, nombrado por su ROL) y `routers/reservas.py`; movió `reservar` él solo. `uv add "fastapi[standard]"`.
  Escribió el molde Pydantic: `UsuarioIn(id, nombre, apellidos, rol)` + `ReservaIn(pista: int, usuarios: list[UsuarioIn],
  fecha_inicio, fecha_fin)`. Vio solo que la lista de usuarios necesita su propio molde. `pista: int` (bien simplificado).
- Decisión: `id` y `rol` los manda el cliente de forma PROVISIONAL (opción A, la más barata de tirar); en el diseño final
  saldrán de la BBDD de usuarios cuando exista "registrar usuario" (riesgo anotado: cliente mandando `"rol": "admin"`).
- Atascos: la explicación con tabla no le llegó (funcionó la analogía camarero/cocina); en el árbol se le cayó dos veces el
  orquestador; nombres del molde no casaban con el dominio (`apellido`, `fecha_final`) + falta de `:` en la clase. Al llegar a
  "pasos del endpoint" se bloqueó y cortó la sesión: "no me estoy enterando de nada". Sesión larga de pasos pequeños
  encadenados → se saturó.
- Nota: VS Code muestra "No module named pip" en el venv de uv — ruido inofensivo de la extensión de Python.
- Dudas para la próxima: retomar con el MAPA del endpoint (camarero: recibe `ReservaIn` → traduce a `Reserva` del dominio →
  `reservar()` → responde / error si choca), en corto y con analogía. Luego que escriba los pasos 1-3 (traducción).

### 2026-10-04 — Endpoint POST de reserva COMPLETO (los 4 pasos del "camarero") + PR fusionado
- Hecho: esqueleto del router (`APIRouter(prefix="/reserva", tags=[...])`, `@router.post`), cableado en `app.py`, y el cuerpo de
  `solicitar_reserva`: construye `Pista`, lista de `Usuario` (bucle, mismo patrón que `cargar()` con `.atributo`) y la `Reserva`;
  llama a `reservar(reserva, RUTA_RESERVAS)` (constante arriba del archivo); `try/except ValueError` → `raise HTTPException(409)`.
  Probado de punta a punta por `/docs`. Rama → PR → merge a `main` pilotado por él.
- Aprendió: `fastapi dev` necesita `__init__.py` para encontrar la raíz (a Python no le hacen falta; a la herramienta sí) —
  eligió ponerlos; leer un traceback buscando SUS archivos e ignorando `.venv`; un archivo JSON vacío no es una lista vacía
  (`[]`), y `guardar` escribe una lista de dicts; Pydantic ya convierte a `datetime` (no re-envolver con `datetime(...)`);
  fechas con `Z` (con zona) no se pueden comparar con las sin zona; 409 Conflict; el borde traduce el error de negocio a HTTP
  (el dominio no sabe de códigos); `raise` vs crear la excepción sin lanzarla; `except` con tipo concreto como filtro.
- Atascos: no recordaba montar router ni import (se resolvió enseñándole SU código de control-gastos); `prefix` sin `/` y
  `.Post` en mayúscula; nombres (`registrar` copiado, errata `rentrada_reserva`) → acabó en `solicitar_reserva`; la HTTPException
  sin `raise` y `except:` a secas — se atascó y hubo que subir a pseudocódigo con huecos.
- Funcionó: arrancar con el mapa de 4 pasos (camarero) y volver a él tras cada paso; usar su propio código antiguo como chuleta.
- Dudas para la próxima: ninguna abierta. Empezar por el molde de salida (qué devuelve cuando sale bien).

### 2026-10-07 / 10 — README al día + MOLDE DE SALIDA (dominio y API desacoplados por los dos lados) + PR fusionado
- Hecho: actualizó el README (sección 4: rol de `app`, `orquestador`, `router`, `modelos`, `persistencia`; la 6 la reescribió el
  mentor a petición suya). Decidió qué ve el socio en la confirmación (pista, quién juega, cuándo) y qué NO (id, rol). Escribió
  `UsuarioOut`/`ReservaOut`, la traducción dominio → salida con bucle, y `response_model`. Rama `feature/molde-salida` → PR → merge.
- Aprendió: traducir al entrar Y al salir (el borde aísla el dominio en ambos sentidos); `response_model` = contrato de salida
  (documenta en `/docs` y filtra lo que sale); **Pydantic solo acepta argumentos con nombre** (`campo=valor`), las dataclass
  también por posición — dos moldes, ambos crean objetos, reglas distintas para rellenarlos; sacar un `int` de dentro de un
  objeto (`.pista.numero`); `fastapi dev` recarga solo al guardar (solo hay que refrescar `/docs`).
- Atascos: en el README describió el router como "endpoints y su lógica" (contradice su regla de interfaz sin lógica) y el
  orquestador como si guardara él; empezó a trabajar en `main` sin rama (avisado → creó la rama sin perder cambios); construyó
  los `Out` por posición y metió el objeto `Pista` donde iba un `int` — no lo había probado antes de enseñarlo.
- Funcionó: apoyarse en SU código (`HTTPException(status_code=..., detail=...)`, `response_model` del inmobiliario) como pista;
  un set de pruebas con resultado esperado para que prediga antes de ejecutar.
- Dudas para la próxima: ninguna abierta. Empezar por el test del endpoint (pytest + cliente de pruebas de FastAPI).

### 2026-10-12 / 13 — Test del endpoint: refactor a `Depends(get_ruta)` + ejercicio aparte de `Depends`
- Hecho: razonó por qué un test no puede usar el `reservas.json` real (2ª ejecución → 409; ensucia datos; un test debe dar
  siempre el mismo resultado). Recordó `Depends` del inmobiliario. Escribió `get_ruta` y la inyectó como parámetro del
  endpoint. Pidió un ejercicio aparte para entenderlo: hizo la mini-app (`/saludo` con Depends como parámetro, `/secreto`
  con `dependencies=[...]` en el decorador) y su primer test de endpoint con `TestClient` (`1 passed`).
- Aprendió: `Depends` = FastAPI llama a la función ANTES del endpoint (no tú); en el decorador → control de paso, el valor
  se tira; como parámetro → te entrega el valor. Por eso se puede sustituir desde fuera en un test. `print` va a la terminal
  (cocina), `return` al cliente. `pytest -v` (nombre de cada test) y `-s` (deja ver los print). Un test necesita
  `def test_...()` sin parámetros, guardar la respuesta y `assert` sobre `.status_code` y `.json()`.
- Atascos: muchos. `return "RUTA_RESERVAS"` con comillas (texto literal en vez de la variable); función nombrada
  `get_repositorio` (copiada); definida DEBAJO del endpoint; volvió a poner `pista: Pista` en `ReservaOut`; puso
  `Depends(get_ruta)` en el decorador y luego `dependencies=[...]` como parámetro de función (confunde los dos sitios);
  propuso un `if` test/real dentro de `get_` (se explicó que el código de producción no debe saber de tests). El test 1 se
  le dio hecho (último peldaño) y se explicó línea a línea con su porqué.
- Dudas para la próxima: **repasar `Depends` y decorador vs. parámetro** (lo pidió explícitamente). Después test 2 del
  ejercicio (él solo) y el test real del endpoint de reservas.

### 2026-10-17 / 21 — Repaso de Depends + tests del endpoint (3, independientes) + PR fusionado
- Hecho: repasó `Depends` (decorador = control de paso, el valor se tira; parámetro = te entrega el valor); se corrigió que
  el valor va DE la función AL parámetro, no al revés. Cerró la práctica (`dependency_overrides` + `.clear()`; `TestClient`
  sí prueba el endpoint, no solo funciones). Escribió `test/test_endpoint.py` con 3 tests y los separó en independientes.
  Rama → PR → merge.
- Aprendió: lo que manda el cliente es entrada (molde); lo que pone el servidor es `Depends`. Tres formatos de una reserva
  (entrada API / salida API / archivo JSON) — no mezclarlos. Reset con `guardar([], RUTA)` reutilizando su persistencia.
  Un test = una cosa; cada test monta su propio escenario (ejecutable solo y en cualquier orden). `.clear()` a mitad de test
  = el siguiente POST va a los datos REALES. FastAPI responde un `HTTPException` como `{"detail": "..."}`. `-v` / `-s`.
  Infografía del recorrido de pytest en `practicas/recorrido_pytest.html`.
- Atascos: muchos de comprensión (dirección del Depends, para qué el `.clear()`, qué hace cada línea del test); renombró las
  funciones de la app con `test_` (confunde el prefijo); intentó encadenar tests que dependían del anterior; copió el formato
  del archivo JSON como si fuera el de la API; `.clear()` en mitad del test. Pidió varias veces el código hecho (se le dio el
  diccionario del caso 1 y el assert de la respuesta esperada).
- Fortalezas: explicó con sus palabras lo que hace cada línea; razonó la limpieza del archivo; propuso él el test del caso
  límite (pegada).
- Dudas para la próxima: ninguna abierta. Arrancar con los pendientes pequeños y elegir la siguiente capacidad.

### 2026-10-23 / 24 — Limpieza de tests + elección de capacidad + dominio de "alta de pista"
- Hecho: pendientes de tests cerrados y mergeados. Razonó la siguiente capacidad (consultar/cancelar reutilizan lo hecho;
  cancelar exige identificar una reserva → consultar primero; consultar necesita la lista de pistas → alta de pista primero,
  "para practicar"). Diseñó por capas, encontró la regla (número repetido) y escribió `crear_pista` + 2 tests.
- Aprendió: el dominio RECIBE los datos, no los muestra ni los pide (su README lo prohíbe); un parámetro es un "apodo" de lo
  que pasa quien llama (y por eso el `append` modifica la lista del orquestador); el `else` dentro del bucle (misma trampa
  que en `choca_con_existentes`); `in` + igualdad de dataclass vs comparar `.numero` explícito; `assert` (condición verdadera)
  vs `pytest.raises` (se espera el error); los tests del dominio van en `test_dominio.py`, los de la puerta en `test_endpoint.py`;
  renombrar con F2 en VS Code (Cmd+Shift+L partió `respuesta_esperada`).
- Atascos: renombró la cosa equivocada (la cafetera como `respuesta`); propuso una función de dominio que mostraba y pedía datos;
  metió los tests de pista en `test_endpoint.py`; pidió el código hecho varias veces (se le dio el test 1 de pista).
- **Petición nueva (en CLAUDE.md):** explicar SIEMPRE el porqué de cada cosa.

### 2026-10-25 — Comentarios en todo el código + persistencia de pistas
- Petición nueva (en CLAUDE.md): todo el código comentado (qué hace cada función y cada línea). El mentor comentó lo
  existente (solo comentarios, verificado); él comenta lo nuevo. El mentor revisa también los comentarios.
- Hecho: PR del dominio de pistas mergeado; renombrado `guardar`/`cargar` a `_reserva`; `guardar_pista` y `cargar_pista`
  escritas y comentadas por él. Corrigió `[asdict(pista)]` (convertía una sola) → comprensión sobre la lista.
- Aprendió: `uv run python` = Python y paquetes del `.venv` del proyecto, desde la raíz; el REPL empieza vacío (hay que
  importar; `NameError`); una función sin `return` devuelve `None` → `guardar(...) == cargar(...)` da False; comparar la
  lista original con la cargada → True. Un comentario que no coincide con el código es peor que ninguno.
- Dudas para la próxima: ninguna. Convertir el round-trip del REPL en test de pytest.

### 2026-10-31 — Test de persistencia de pistas (round-trip) + MAPA VISUAL interactivo
- Petición nueva (en CLAUDE.md, para TODOS los proyectos): mapa visual interactivo (artefacto HTML) con capas, flujos
  animados, dependencias y cobertura de tests; el mentor lo actualiza en cada avance. Creado el de este proyecto (28-oct).
- Hecho: `test_pistas_guardadas_se_cargan_iguales` en `test/test_persistencia.py`, en verde junto al resto.
- Aprendió: test de caja negra (el test de persistencia NO importa `json`/`asdict`: son tripas del repositorio); un test,
  una capa (no usar `crear_pista` en el test de persistencia); `[ ]` lista vs `{ }` dict/conjunto (claves de dict repetidas
  se pisan); leer la traza de abajo arriba hasta la primera línea propia (petó en `repositorio.py` pero el fallo estaba en el
  test); sin `assert` la comparación se tira y el test pasa siempre; hacer fallar el test a propósito para ver que PUEDE
  fallar (añadió el `assert` él solo); `"w"` ya vacía el archivo (el reset previo sobra); dos elementos para pillar el bug
  "solo guarda uno".
- Atascos: importó primero `json`/`asdict` y luego `crear_pista` en vez de la clase `Pista` (molde vs función); errata en
  el nombre del archivo (`perisistencia`) vs `.gitignore`; preparó un dict con clave repetida en vez de `list[Pista]`;
  enseñó código sin ejecutarlo. Se saturó con la explicación de la traza en tabla → funcionó ir idea a idea con analogía
  (almacén/carrito/cajas). Nombres: pidió que los cambiara el mentor (se cambiaron solo nombres y comentarios).
- Tarde: PR #11 mergeado; arrancado el orquestador de pistas (ubicación, firma tipada, imports y plan en comentarios).
  Aprendió `git checkout -b` (crear + entrar en la rama); el orquestador no es "donde habla el usuario" (eso es el router),
  sino el jefe de cocina que sirve a las puertas; tipar = `:` en parámetros y `->` en lo que devuelve, y el tipo hay que
  importarlo (las anotaciones se evalúan al definir). Atascos: quitó imports para que el comentario cuadrara (al revés: el
  comentario se adapta al código); fusionó "pasar la lista a guardar_pista" con el `return` (llamar ≠ devolver) — el mentor
  le escribió los dos comentarios a petición suya.
- Dudas para la próxima: ninguna. Retomar picando el cuerpo de `dar_de_alta_pista`.

### 2026-11-01 — Orquestador de pistas escrito + tipado de todo el proyecto
- Hecho: cuerpo de `dar_de_alta_pista` (cargar → crear_pista → guardar_pista → return). Firmas tipadas en todo el proyecto
  (el mentor, a petición). Decidió router de pistas en archivo nuevo y probar el orquestador vía endpoint.
- Aprendió: el parámetro sin tipar/en singular (`guardar_pista(pista, ...)`) le confundió → el porqué de tipar y nombrar en
  plural; memoria (fotocopia en la mesa) vs disco (archivador): `crear_pista` solo apunta en la lista en memoria, el único que
  escribe en disco es `guardar_pista`; la lista que pasas es LA MISMA (no una copia); `return` termina la función (lo que va
  después no se ejecuta); se tipan firmas, no variables locales.
- Atascos: pasó a `guardar_pista` la pista suelta en vez de la lista; luego volvió a cargar del disco tras `crear_pista`
  (perdía la nueva sin error); luego hizo `return crear_pista(...)` saltándose el guardar. Lo desbloqueó la analogía
  fotocopia/archivador, ir idea a idea.
- Dudas para la próxima: ninguna. Arrancar el router de pistas.

### 2026-11-02 — Router `/pista` funcionando + primera pista sin archivo + Depends de la ruta
- Hecho: router de pistas completo y enchufado; `cargar_pista` tolera archivo inexistente; ruta inyectada con Depends.
- Aprendió: un router por recurso (`app.py` = cuadro de enchufes); `fastapi dev` (recarga, solo local) vs `run` (producción);
  `raise` (pasa el problema) vs `return` (ya sé la respuesta: "no hay archivo" = "no hay pistas"); `"a"`/`"w"` no permiten
  leer y cargar no debe crear archivos (efecto secundario); `get_ruta` (la función) vs `get_ruta()` (la llamo yo, me salto
  Depends) vs `ruta` (lo que me entrega FastAPI) — lo explicó con sus palabras; los nombres deben decir DE QUÉ son.
- Atascos: copió la cabecera de reservas (import de `reservar`); `numero: id`; comillas triples para "aparcar" un parámetro
  (error de sintaxis); `Pista(nueva_pista)` en vez de `.numero`; re-lanzó el FileNotFoundError; pasó `get_ruta()` y luego
  `get_ruta` en vez de `ruta`. Pidió al mentor varios remates (comentarios, renombrado `get_ruta_pistas`).
- Dudas para la próxima: ninguna. Empezar por dónde viven los tests de pistas.

### 2026-11-07 — Cabecera de los tests del endpoint de pistas + repaso visual de Depends
- Hecho: archivo de tests nuevo por puerta, cabecera comentada, plan de 3 casos. Infografía de repaso
  `recursos/depends-recepcion.html` (nueva carpeta `recursos/`, enlazada desde FUNDAMENTOS).
- Aprendió (repaso): en `dependency_overrides[A] = B`, A (entre corchetes) es la de PRODUCCIÓN que se sustituye y B la de
  prueba que la sustituye; se importa la de producción para poder NOMBRARLA como clave.
- Atascos: comentarios de las dos funciones de ruta intercambiados (producción vs prueba); se resolvió con la infografía y
  una tabla línea/qué hay debajo/qué dice. No contestó directamente la pregunta de qué va en cada lado, pero luego escribió
  el aviso bien en un comentario.
- Tarde: 3 tests del endpoint de pistas en verde. Aprendió: `json=` es el «Request body» de /docs (dict con la forma de
  `PistaIn`); el test habla con la puerta en JSON, no crea objetos `Pista` (caja negra); el test devuelve `None` (comprueba,
  no produce); constante compartida en MAYÚSCULAS = «léela, no la cambies».
- Atascos: el caso 2 dependía del caso 1 (lo confesaba su propio comentario) → lo arregló montando su escenario.
- Dudas para la próxima: ninguna.

### 2026-11-08 — Consultar disponibilidad: diseño macro + regla del dominio
- Hecho: PR #13 por su cuenta. Diseño de la capacidad (contrato GET + query params, datos, capa de la regla) y regla escrita.
  Mapa: orquestador agrupado en bloque propio (petición suya) + barra de progreso de la nueva capacidad.
- Aprendió: GET = solo leer vs POST = crear; query params para filtrar; reservas.json no basta (una pista sin reservas no
  aparece); «¿lo decide el club o la tecnología?» para ubicar una regla; reutilizar `choca_con_existentes` con una reserva
  HIPOTÉTICA; `not` invierte una condición; un dict no es un objeto del molde (no tiene `se_solapa_con`); la pregunta
  (reserva hipotética) vs la respuesta (la pista).
- Atascos: puso la regla en el orquestador; el dominio llamando a `cargar_pista()` y a `solicitar_reserva` (flechas al
  revés); `{}` en vez de `Reserva(...)`; creía que `choca_con_existentes` da True si NO choca (se demostró ejecutándolo);
  `append` de la reserva en vez de la pista. Pidió al mentor los comentarios-plan de la función.
- 2026-11-09: tests del dominio en verde. Aprendió: un test por caso (pytest para en el primer assert que falla; el nombre
  localiza el fallo); `Reserva(1, ...)` ≠ `Reserva(Pista(1), ...)` (`Pista(1) == 1` es False → nada chocaba); lo esperado
  debe ser `[Pista(2)]`, no `[2]`. Corrigió él solo la expectativa errónea del caso 1. Nombres/comentarios: los cambió el
  mentor a petición suya.
- 2026-11-09 (2): orquestador de disponibilidad. Aprendió: este orquestador no guarda (coherente con el GET); el resultado de
  la regla hay que DEVOLVERLO (sin `return` el router recibiría None); `print` en persistencia no llega al usuario y ensucia
  el servidor (rastro → `logging`). Olvidó al principio cargar las reservas y el `return`. Comentarios de `cargar_reserva`:
  el mentor, a petición suya.
- 2026-11-09 (3): router GET. Aprendió: query params = parámetros simples tipados en la firma (el nombre del parámetro es el
  de la URL); FastAPI convierte texto → datetime y da 422 solo; formato ISO `2026-11-14T18:00`; `list[PistaOut]` en
  response_model y en `->`; pasar argumentos con nombre evita errores de orden; `PistaOut(numero=...)` = fabricar el molde
  de salida con el campo por nombre. Atascos: import `routers.pistas` sin `interfaz.`; `int` en vez de `datetime`;
  `response_model` sin `list`; devolver números sueltos en vez de `PistaOut`; editó pistas.json a mano sin guardar
  (se le recomendó dar de alta por la API).
- Dudas para la próxima: ninguna.

### 2026-11-11 — Test del endpoint de disponibilidad: capacidad completa
- Hecho: test del GET con dos overrides y escenario completo (crea la reserva él mismo). 16 en verde.
- Aprendió: un archivo de tests por router; un endpoint que lee dos archivos necesita DOS overrides; `cliente.get(...,
  params={...})` monta la URL con query params (claves = nombres de los parámetros del endpoint); la ruta completa incluye
  el `prefix` del router; el TestClient no necesita el servidor levantado; mejoró por iniciativa propia el escenario
  (crear una reserva para que una pista NO salga libre).
- Atascos: ruta sin `/reserva`; esperaba un dict `{"numero": 2}` en vez de la lista; `-> list[Pista]` en un test; POST de
  preparación sin comprobar. Pidió solo pistas (no soluciones) para depurar — buena señal de independencia.
- Dudas para la próxima: ninguna. PR y elegir siguiente capacidad.

### 2026-11-13/14 — Cancelar reserva: diseño (id UUID) + dominio + persistencia + regla con tests
- Hecho: diseño completo razonado por él (identificación, quién genera el id, verbo, código, dónde viaja el id); README
  §4 y §6 puestos al día (por el mentor, a petición suya); id UUID en Reserva; persistencia del id; regla + 2 tests.
- Aprendió: identificador natural (pista+inicio, único por la regla de no solapar) vs id propio (sobrevive a modificar);
  autoincremento de BBDD vs UUID (adivinable vs no; quién lo genera); DELETE + 404; path (dirección de UNA cosa) vs query
  (filtrar) vs cuerpo (datos para crear/cambiar); valor por defecto (DNI al nacer vs enseñar el que tienes);
  `field(default_factory=uuid4)` vs `= uuid4()` (uno para todos); `UUID(texto)` como `datetime.fromisoformat`; `remove` +
  `return` corta el bucle; `with` (portero que hace algo al entrar y al salir); `raise` lanza vs `pytest.raises` espera.
- Atascos: quería que la regla recibiera solo el id (el dominio no carga datos); confundió recorrido del socio («mis
  reservas» → elegir) con la regla de cancelar; `id: UUID = uuid4` dentro de una llamada (`:` declara vs `=` valor);
  `reserva["id"]` en un objeto; `raise` dentro del for (crónico); `remove(reserva.id)`; dos tests con el MISMO nombre
  (el primero no se ejecutaba) y pasar la reserva entera en vez de `.id` → verde que mentía. Lo detectó contando tests.
- 2026-11-15: orquestador de cancelar + id en la salida. Aprendió: sin `guardar_reserva` la cancelación solo ocurre en la
  «fotocopia» (fallo silencioso, demostrado ejecutando); guardar lo que devuelve la regla en una variable para poder
  guardar antes del `return`; `default=str` no cambia el formato (sigue siendo JSON): convierte a texto lo que JSON no
  entiende (datetime, UUID) — por eso cada `guardar_*` guarda lo suyo; en Pydantic el nombre antes del `=` debe ser el del
  campo (`id_reserva=` → «Field required: id»); `.pop("clave")` saca una clave de un dict; un valor aleatorio no se compara
  con un fijo: se separa y se comprueba su forma. Atascos: faltaba guardar; `guardar_pista` en vez de `guardar_reserva`.
- 2026-11-15 (tarde): endpoint DELETE. Aprendió: path param = llave en la ruta + parámetro con el MISMO nombre (si no
  coinciden, FastAPI lo trata como query → 422 «Field required»); FastAPI valida el UUID de la ruta (422); devolver un objeto
  del dominio con response_model falla si los campos no encajan (pista objeto vs int) → traducir siempre a ...Out. Atascos:
  sin try/except (500); response_model=Reserva; ruta /cancelar/{id}; nombre igual a la regla; no guardar ni devolver el
  resultado; Pydantic por posición (ReservaOut y UsuarioOut) — punto flaco crónico, se le dio la línea de UsuarioOut.
- Noche: empezó los tests del DELETE; repaso de qué preparar (por la puerta, no con el dict) y cómo montar la URL (f-string
  con el prefijo).
- Dudas para la próxima: ninguna.

### 2026-11-18 — Tests del DELETE: capacidad «cancelar» completa
- Hecho: 3 tests del DELETE, uno por caso. 21 en verde.
- Aprendió: ejecutar un solo test (`archivo::función`), `-s` para ver prints, `-k` para filtrar por nombre; leer una clave
  de un dict con `["clave"]` (vs `{}` crear dict vs f-string); f-string para meter el id en la URL; dos 404 distintos (el
  nuestro vs ruta inexistente) → comprobar el mensaje; UUID válido-inexistente (404, `uuid4()`) vs texto sin forma de UUID
  (422); `"...+1"` dentro de comillas es texto, no suma.
- Atascos: preparar con `guardar_reserva([dict])` (pide objetos) → POST por la puerta; URL sin prefijo `/reserva` (404);
  `{id}` en vez de `["id"]`; intentó «id+1» para el 404; faltaban `.clear()`.
- Dudas para la próxima: ninguna. PR y elegir siguiente capacidad.

### 2026-11-21/22 — Arranca PostgreSQL: diseño, Docker, esquema y primera función
- Hecho: decisión PostgreSQL + Docker; diseño de 4 tablas (README); compose.yaml; psycopg; esquema.sql ejecutado;
  cargar_pista sobre PostgreSQL.
- Aprendió: una celda = un dato (1ª forma normal; los arrays de Postgres se evitan); relación muchos-a-muchos → tabla
  intermedia; PRIMARY KEY (simple y de pareja — es una regla, no crea columnas) y REFERENCES (clave foránea, la BBDD
  vigila que exista lo apuntado); tipos INTEGER/TEXT/TIMESTAMP/UUID; compose.yaml (servicio, imagen, variables, puertos,
  VOLUMEN para que los datos sobrevivan al contenedor); `docker compose up -d`/`ps`/`exec`; driver psycopg; cadena de
  conexión; CREATE TABLE IF NOT EXISTS (idempotente) y el orden por las FK; `;` al final de cada sentencia;
  `with psycopg.connect()`, `.execute()`, `.fetchall()` → lista de tuplas, `fila[0]`; refactorizar en pasos seguros
  (cambiar lo de dentro sin tocar lo de fuera, luego mejorar el contrato).
- Atascos: quería columna `usuarios` en reservas (el enlace vive solo en la intermedia); usuarios.id como UUID (el modelo
  es int); faltaba `;`; nombres en plural en la intermedia; copió la constante del ejemplo de la biblioteca; firma
  `ruta = DIRECCION: str` (orden nombre : tipo = valor).
- 2026-11-28: guardar_pista. Aprendió: la FK impide borrar pistas con reservas (y tiene razón); `ON CONFLICT ... DO
  NOTHING`; INYECCIÓN SQL y por qué nunca f-strings en SQL → parámetros `%s` + tupla aparte (un %s por columna, tupla de un
  elemento con coma); TODO el SQL dentro de las comillas; el `with psycopg.connect` confirma al salir (commit) o deshace;
  `OperationalError ... Connection refused` = el servidor no está (Docker parado), no es tu código; el volumen conserva los
  datos. Atascos: columna `valor` inventada (par clave-valor); `asdict` innecesario; ON CONFLICT fuera de las comillas.
- 2026-11-28 tarde / 30: cargar_reserva. Aprendió: el JOIN devuelve una fila por jugador; consulta con columnas explícitas
  en orden fijo (no SELECT *) porque se leen por posición; probar el SQL en psql antes de meterlo en Python; textos
  pegados sin espacio al partir líneas → comillas triples; psycopg ya devuelve UUID y datetime (no hay que convertir);
  agrupar filas con un dict id → objeto (`dict[clave] = valor`, `clave in dict`, `list(dict.values())`); el `if` evita
  crear la misma reserva en cada fila (sin él se machaca y se pierden jugadores). Atascos: unió `pistas` sin necesidad y
  faltaba `usuarios`; erratas al copiar (coma antes de FROM, `reserva_usuarios.id`); `reservas[0]`; `Reserva` sin llamar;
  usuarios en un segundo bucle separado y posiciones corridas (5-8). Pidió repasarlo otra vez mañana.
- 2026-12-02: repaso y cierre de cargar_reserva. Aprendió: fetchall da una fila por cada inscripción (de todas las reservas);
  `.values()` (contenido) vs `.keys()` (pestañas) y `list(...)`. Arregló él solo `Pista(fila[1])`.
- 2026-12-02 (2): guardar_reserva. Aprendió: orden de borrado (de lo que apunta a lo apuntado) inverso al de inserción;
  los usuarios no se borran; transacción = todo o nada (si falla a mitad no pierdes lo viejo); bucles anidados para llegar
  a los usuarios de cada reserva; el enlace va después de insertar la reserva (FK); sacar `pista.numero` para la celda.
  Atascos: borrados en orden inverso; sangría fuera del with; paso 5 fuera del bucle.
- 2026-12-02 (3): .env y variables de entorno. Aprendió: secretos fuera del código; mismo código, distinto .env por máquina;
  `.env.example` para el equipo; `os.environ` como diccionario de variables del sistema; nombre de instalación
  (python-dotenv) ≠ nombre de import (dotenv).
- Dudas para la próxima: ninguna. Seguir con load_dotenv en app.py y get_ruta leyendo DATABASE_URL.
- 2026-12-03: app y tests conectados a PostgreSQL → 23 passed. Hecho: `load_dotenv()` solo en app.py; `get_ruta()` y
  `get_ruta_pistas()` devuelven `os.environ["DATABASE_URL"]`; BD `reservas_test` (ya existía) + esquema; `conftest.py`
  con `load_dotenv()` y fixture `@pytest.fixture(autouse=True)` que hace `TRUNCATE` de las 4 tablas antes de cada test;
  constantes de test = `os.environ["DATABASE_URL_TEST"]`; los tests que hacen POST /reserva crean antes `Pista(1)` (FK).
  Aprendió: variables de entorno como "mochila" del programa; leer la mochila funciona si ya está llena en ese momento
  (routers: dentro de la función; tests: conftest corre antes); constante (llamadas directas) vs función (Depends);
  conftest.py y fixtures; TRUNCATE vs DELETE vs DROP; test que dependía de datos sobrantes (409) y de una FK sin preparar.
  Atascos: borró las constantes en vez de cambiar su valor; necesitó ayuda directa con la línea guardar_pista en 5 tests.
- Siguiente: retoques de comentarios en conftest (decorador pegado al def; "vacía las tablas"); quitar los
  `guardar_reserva([])`/`guardar_pista([])` de los tests (ya los cubre el fixture); borrar el JSON aparcado en
  repositorio.py y los .json sobrantes; commit (+ .env.example, NUNCA .env) y PR de feature/postgres.
- Bug destapado (para después): reservar una pista que no existe da 500 (FK) → el dominio debería validarlo (404).
- 2026-12-04: limpieza y PR #19 fusionada → migración a PostgreSQL TERMINADA. Commit "en verde" antes de limpiar;
  quitó vaciados redundantes de los tests, imports/constantes sin uso (truco del gris), el JSON aparcado de repositorio.py
  (git ya guarda la historia) y los .json; README actualizado (cómo arrancar, decisiones de BBDD). Aprendió: `git add -A`
  (todo: M/U/D; mirar `git status` antes por el .env), `push -u` (emparejar rama local con la remota).
  Consejo: mensajes de commit que digan QUÉ cambió ("fin testeos" no lo dice).
- Siguiente: opción B (repositorio eficiente) o el bug del 500 al reservar una pista inexistente.
- 2026-12-07/19: bug del 500 arreglado (rama feature/validar-pista-reserva). Excepción propia `PistaNoExiste(Exception)`
  en el dominio; `crear_reserva` recibe `pistas: list[Pista]` y la comprueba PRIMERO (cláusula de guarda), luego el
  solapamiento; el orquestador carga las pistas con `cargar_pista(ruta)` (misma BBDD) y se las pasa; el router
  `except PistaNoExiste` → 404 (encima del ValueError → 409). Tests: dominio (11) + endpoint 404 con pista 7 → 25 passed.
  Aprendió: excepciones propias (clase que hereda de Exception), raise (lanzar) vs except (atrapar), los except se prueban
  en orden, lo no atrapado sube → 500; pytest.raises solo atrapa su tipo; al cambiar una firma, buscar quién la llama;
  el dominio NO llama al repositorio (el orquestador carga y pasa); git stash para cambiar de rama con cambios a medias.
  Intuición propia: el orquestador "engloba todo" → capa de APLICACIÓN (casos de uso), separarla en otra rama.
  Atascos: pensó que el dominio llamaría al repositorio; confundió guardar_reserva con crear_reserva; pidió repasar
  excepciones con calma (infografía recursos/excepciones-propias.html).
- Siguiente: fusionar la PR; luego refactor capa de aplicación (orquestador fuera de interfaz/) y opción B.
- 2026-12-20: PR #21 (docs que se habían quedado fuera de la #20: una PR solo fusiona los commits que tiene al pulsar
  Merge). Refactor capa de aplicación (PR #22): `interfaz/orquestador.py` → `aplicacion/orquestador.py`, imports de los
  dos routers actualizados, 25 passed antes y después. Aprendió: refactor = cambiar estructura sin cambiar comportamiento
  (verde antes → verde después); ERROR (no se pudo importar el archivo) vs FAILED (falló un assert); "A importa a B" =
  en A hay `from B import`; carpeta = capa, archivo = contenido; git detecta el movimiento como R (renamed).
  Preguntó si esto son microservicios → no: monolito en capas (casi arquitectura limpia/hexagonal); los microservicios
  cortan en vertical por área de negocio y se hablan por red. Mapa rehecho con 4 capas + flujo 404.
- Siguiente: opción B (repositorio eficiente) o nueva capacidad.
- 2026-12-20 (2): arranca OPCIÓN B (rama feature/repositorio-eficiente). Diseño: el dominio no cambia; el repositorio
  pasa de "cargar todo / reescribir todo" a `cargar_reservas_que_solapan(nueva, dir)` (SELECT con WHERE: misma pista y
  `r.fecha_inicio < %s AND %s < r.fecha_fin`, la regla de se_solapa_con traducida a SQL), `insertar_reserva(nueva, dir)`
  (usuarios ON CONFLICT → reserva → enlaces, una transacción) y más adelante `borrar_reserva(id, dir)`.
  Hecho: las dos funciones + test de cargar_reservas_que_solapan (A se pisa, B pegada, C otra pista) → 2 passed.
  Aprendió: en SQL `=` (no `==`), condiciones con AND (no comas), VALUES solo en INSERT, valores de fuera con %s en el
  orden de la tupla; comillas triples para SQL de varias líneas (textos "..." seguidos se pegan sin espacios); append
  mete UN elemento; un objeto de la BBDD lleva su id real; un test comprueba lo que la función PROMETE (comparar id,
  no el objeto entero, si vuelve sin usuarios). Atascos: volvió a llamar a guardar_reserva en vez de la función
  probada; tupla metida dentro de las comillas; comparó Reserva con UUID.
- Siguiente: test `test_insertar_reserva_no_toca_las_demas` (previa guardada + nueva insertada → cargar_reserva trae
  las 2, comparando con `in`); luego `reservar` usa las funciones nuevas y los tests de endpoints deben seguir verdes.

## Conceptos afianzados (demostrados, no solo leídos)

- [x] Separación en capas y el "qué hace / qué tiene prohibido" de cada una.
- [x] Dirección de dependencias (apunta al dominio) distinta del flujo de datos (va y vuelve).
- [x] Modelado de dominio: la Reserva como franja; no filtrar detalles de persistencia en el dominio.
- [x] Higiene de proyecto: uv/pyproject, entorno aislado, .gitignore (versionar la receta, no el plato),
      git (staging → commit), push a GitHub.
- [x] Dataclass tipada (`:` anota, no `=` asigna); molde (clase) vs objeto (instancia); guardar objetos en variables.
- [x] Composición con objetos reales; `datetime` como clase que se instancia; argumentos por posición vs con nombre.
- [x] Lógica de solapamiento de franjas (dos comparaciones con `and`); una función sí/no devuelve la condición directamente.
- [x] Recargar el REPL para ver cambios del archivo; predecir-y-comprobar al testear.
- [x] Recorrer una lista con `for` + decidir con `if`/`se_solapa_con`; patrón "return True a la primera, return False al final".
- [x] La sangría en Python define qué va dentro/fuera de un bucle (bug del `return` dentro vs. fuera del `for`).
- [x] Flujo de trabajo en equipo con git: rama de feature, commit, push, Pull Request, review, merge, sync y borrado de rama.

- [x] Serialización/deserialización: objeto <-> texto JSON. `asdict`; `json.dump`/`dumps` y `load`/`loads` (la `s` = string/texto); `datetime` con `.isoformat()` y `datetime.fromisoformat()`.
- [x] Reconstruir objetos anidados desde dicts: json devuelve dicts (acceso `["clave"]`, no `.atributo`); acceso encadenado; construir cada objeto desde sus campos.
- [x] List comprehension; una carpeta es paquete importable sin `__init__.py` (namespace package).

- [x] Molde de entrada Pydantic con modelo anidado (`list[UsuarioIn]`) en el borde, separado del dominio (dataclass).
- [x] Endpoint FastAPI completo: router + cableado, traducir entrada Pydantic → objeto de dominio, llamar al orquestador, y traducir el error de dominio a HTTP (`try/except ValueError` + `raise HTTPException(409)`).
- [x] Molde de salida (`...Out` + `response_model`): traducir dominio → salida en el borde; no exponer datos internos (id, rol).
- [x] Pydantic se construye solo con argumentos con nombre (`campo=valor`); dataclass admite también posición.
- [x] Tests de endpoint con `TestClient` + `dependency_overrides`: inyectar una ruta de prueba, resetear el archivo, tests independientes.
- [x] Test de persistencia como caja negra (round-trip preparar → actuar → comprobar con `assert`); comprobar que un test PUEDE fallar.
- [x] Testing con pytest: archivos `test_*.py` y funciones `def test_*()` (sin parámetros, o pytest los toma por fixtures); `assert` / `assert not`; `pytest.raises` para afirmar que se lanza una excepción; `conftest.py` vacío en la raíz resuelve el `ModuleNotFoundError` (pone la raíz en el path); cubrir caso positivo Y negativo (+ límite).

## A vigilar (puntos flacos crónicos)

- `[ ]` (lista) vs `{ }` (dict/conjunto): repetido el 2026-10-31. 2026-11-08: dict en vez de `Reserva(...)`.
- Memoria vs disco: cree que el dominio ya guarda en el archivo; repasar el viaje cargar→decidir→guardar (2026-11-01).
- Copiar cabeceras/bloques de otro archivo sin releer (arrastra imports y comentarios de reservas).
- Llamar a una función (pasarle algo) ≠ `return` (devolver a quien te llamó): los fusionó el 2026-10-31.
- Importar la función cuando necesita la clase-molde (`crear_pista` vs `Pista`); variables con Mayúscula parecen clases.

- Tiende a empezar por los OBJETOS/piezas en vez de por capacidades/capas.
- Tiende a nombrar por la tecnología (frontend, bbdd) en vez de por el rol (interfaz, persistencia).
- Prefijo `test_` solo para funciones que SON tests (no para las piezas que usan, ni para la app).
- Tests que dependen del anterior: cada test monta su escenario.
- Confunde los dos sitios de `Depends` (decorador vs. parámetro) — repasar hasta que salga solo. 2026-11-02: en el cuerpo se usa la VARIABLE (`ruta`), nunca `get_ruta()` ni `get_ruta`.
- Comillas vs. variable: `"RUTA"` (texto) vs `RUTA` (valor).
- Enseña código sin probarlo antes: pedirle que lo ejecute/pruebe él antes de pasarlo a revisión.
- Olvida crear la rama antes de empezar (empezó en `main` el 2026-10-10).
- Sesiones largas de pasos pequeños encadenados le saturan (2026-10-03 tarde): cortar antes, recolocar el mapa más a menudo, y preferir analogías a tablas.
- Con temas NUEVOS o desconocidos (p.ej. git), ir aún más despacio y UNA sola cosa a la vez: se abruma si se le juntan varios pasos o jerga nueva (pasó al arrancar el 2026-09-23).
- 2026-12-22: opción B para RESERVAR completa → 27 passed (los tests de endpoints, sin tocar, siguen verdes).
  Test `insertar_reserva`: 3 previas + nueva, `cargar_reserva` → len 4 + `in` de cada una. `reservar()` ahora:
  cargar_reservas_que_solapan → cargar_pista → crear_reserva → insertar_reserva.
  Aprendió: comparar listas con `==` exige el mismo orden y SQL sin ORDER BY no lo garantiza → test frágil; usar len + in.
  Los tests comprueban que el resultado es correcto, no que sea eficiente (con cargar_reserva también pasaban).
  Su intuición de un `assert len(...) == 0` en el orquestador: no, la regla ya la aplica el dominio, el orquestador
  solo coordina, y en código de la app se usa raise (assert es para tests). Nunca carga parcial + guardar_reserva
  (borraría el resto). Se perdió dos veces (orden en listas, y qué línea cambiar): explicar con ejemplo mínimo.
- Siguiente: commit + PR de reservar eficiente; después cancelar con borrar_reserva y disponibilidad filtrada.
- 2026-12-22/24: PR #23 fusionada (reservar eficiente). Empieza CANCELAR eficiente (rama feature/cancelar-eficiente).
  Diseño: leer SOLO esa reserva por id CON usuarios (la respuesta del DELETE los devuelve: devolver [] cambiaría la
  API aunque los tests siguieran verdes) → dominio `cancelar_reserva` sin cambios (lista de 0 o 1; 0 → ValueError → 404)
  → `borrar_reserva(id)`: DELETE primero en reserva_usuarios (lo que apunta) y luego en reservas → devolver la reserva.
  Preguntó por qué no un DELETE directo: perderías la reserva a devolver y el 404 (un DELETE de un id inexistente borra
  0 filas sin error). Repasos: tupla (lista fija, `(x,)` con coma), fetchall = lista de tuplas (una fila por jugador),
  el diccionario por id es un "archivador de carpetas" para agrupar filas en UNA Reserva; la persistencia construye
  Reserva, no ReservaOut (eso es del router).
- (hecho 26-27/12) terminar el bucle del diccionario en `cargar_reserva_por_id` (SQL y tupla ya bien);
  después su test, `borrar_reserva` + test, el orquestador, y tests de endpoints en verde.
- 2026-12-26/27: CANCELAR eficiente terminado (rama feature/cancelar-eficiente). `cargar_reserva_por_id` (JOIN + WHERE id,
  versión simple sin diccionario: `if filas:` → Reserva con filas[0] → bucle de Usuario → `reserva.usuarios = ...` →
  `return [reserva]`; si no, `return []`), `borrar_reserva` (2 execute: reserva_usuarios y luego reservas) y el
  orquestador: cargar 0/1 → dominio decide → borrar → devolver la reserva del dominio. Tests: existe (2 jugadores +
  otra reserva, compara la reserva entera), no existe (uuid4 → []), borrar (queda solo la B). Total 28 (+2 prácticas = 30).
  Aprendió (pidió ir paso a paso, sin solución): truthiness (`if not filas` / `if filas`; vacío = falso) y que la
  cláusula de guarda es una costumbre, no una regla; `filas[0][1]` = fila, luego columna; a un objeto se accede por
  NOMBRE (`reserva.usuarios`), a lista/tupla por POSICIÓN; DELETE no lleva columnas; un execute = una consulta;
  leer errores: última línea + `params =`; no cambiar la firma de una función sin cambiar a quien la llama;
  el dominio va ANTES de borrar (DELETE de id inexistente no falla → sin dominio no hay 404); guardar lo que
  devuelve una función. Preguntó si pasar la lista al dominio era cargar todas: no, es la lista de 0 o 1.
- Siguiente: commit + PR; después disponibilidad filtrada (última pieza de la opción B) y borrar cargar_reserva/guardar_reserva.

