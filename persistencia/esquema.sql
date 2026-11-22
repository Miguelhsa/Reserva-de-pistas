-- Pistas del club: las identifica su número
CREATE TABLE IF NOT EXISTS pistas (
    numero INTEGER PRIMARY KEY
);

-- Usuarios del club: los identifica por su id
CREATE TABLE IF NOT EXISTS usuarios(
    id INTEGER PRIMARY KEY,
    nombre TEXT,
    apellidos TEXT,
    rol TEXT
);

-- Reservas: identifica las reservas por su id (UUID)
CREATE TABLE IF NOT EXISTS reservas(
    id UUID PRIMARY KEY,
    pista INTEGER REFERENCES pistas(numero),
    fecha_inicio TIMESTAMP,
    fecha_fin TIMESTAMP
);

--Tabla auxiliar que conecta los id_reservas con los usuarios
-- un id reserva tendra muchos id usuarios
CREATE TABLE IF NOT EXISTS reserva_usuarios(
    reserva_id UUID REFERENCES reservas(id),
    usuario_id INTEGER REFERENCES usuarios(id),
    PRIMARY KEY (reserva_id, usuario_id)
);