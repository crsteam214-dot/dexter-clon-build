-- schema.sql — clon Dexter v1 (RECONSTRUIDO, generado por tools/build.py)
-- Fuente: spec/entidades.json (39 entidades, 350 campos, TODAS RECONSTRUIDO).
-- La BD real de Dexter no existe en el material (0 archivos .db/.sqlite/.sql).
-- Cada entidad tiene id/created_at/updated_at + columnas tipadas por campo
-- conocido + columna 'data' (JSON completo del payload).

PRAGMA foreign_keys = ON;

-- Entidad RECONSTRUIDA: usuario (1 campos en spec)
CREATE TABLE IF NOT EXISTS "usuario" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "muted" INTEGER
);

-- Entidad RECONSTRUIDA: dispositivo (13 campos en spec)
CREATE TABLE IF NOT EXISTS "dispositivo" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "expected_revision" REAL
,    "patch" TEXT
,    "scope" TEXT
,    "request_id" TEXT
,    "feature" TEXT
,    "paused" INTEGER
,    "device_id" TEXT
,    "state" TEXT
,    "reason" TEXT
,    "ok" INTEGER
,    "unlocked" TEXT
,    "error" TEXT
,    "summary" TEXT
);

-- Entidad RECONSTRUIDA: sesion_acceso (4 campos en spec)
CREATE TABLE IF NOT EXISTS "sesion_acceso" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "device_id" TEXT
,    "ok" TEXT
,    "unlocked" TEXT
,    "error" TEXT
);

-- Entidad RECONSTRUIDA: suscripcion_billing (8 campos en spec)
CREATE TABLE IF NOT EXISTS "suscripcion_billing" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "plan" TEXT
,    "interval" TEXT
,    "reason" TEXT
,    "comment" TEXT
,    "credits" REAL
,    "events" TEXT
,    "surface" TEXT
,    "offer" TEXT
);

-- Entidad RECONSTRUIDA: ticket_evento (3 campos en spec)
CREATE TABLE IF NOT EXISTS "ticket_evento" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "ticket" TEXT
,    "events" TEXT
);

-- Entidad RECONSTRUIDA: evento_telemetria (3 campos en spec)
CREATE TABLE IF NOT EXISTS "evento_telemetria" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "ticket" TEXT
,    "events" TEXT
);

-- Entidad RECONSTRUIDA: comando (5 campos en spec)
CREATE TABLE IF NOT EXISTS "comando" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "commands" TEXT
,    "ok" TEXT
,    "error" TEXT
,    "placeholders" TEXT
,    "limits" TEXT
);

-- Entidad RECONSTRUIDA: nota (4 campos en spec)
CREATE TABLE IF NOT EXISTS "nota" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "ok" TEXT
,    "notes" TEXT
,    "error" TEXT
,    "note" TEXT
);

-- Entidad RECONSTRUIDA: recordatorio (3 campos en spec)
CREATE TABLE IF NOT EXISTS "recordatorio" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "reminders" TEXT
,    "ok" TEXT
,    "error" TEXT
);

-- Entidad RECONSTRUIDA: temporizador (3 campos en spec)
CREATE TABLE IF NOT EXISTS "temporizador" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "timers" TEXT
,    "ok" TEXT
,    "error" TEXT
);

-- Entidad RECONSTRUIDA: encuesta (4 campos en spec)
CREATE TABLE IF NOT EXISTS "encuesta" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "ok" TEXT
,    "active" TEXT
,    "last_ended" TEXT
,    "error" TEXT
);

-- Entidad RECONSTRUIDA: sorteo (5 campos en spec)
CREATE TABLE IF NOT EXISTS "sorteo" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "ok" TEXT
,    "active" TEXT
,    "last_ended" TEXT
,    "error" TEXT
,    "giveawayId" TEXT
);

-- Entidad RECONSTRUIDA: recompensa (21 campos en spec)
CREATE TABLE IF NOT EXISTS "recompensa" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "ok" TEXT
,    "brief" TEXT
,    "reason" TEXT
,    "available" TEXT
,    "done" TEXT
,    "version" TEXT
,    "prefill" TEXT
,    "credits" TEXT
,    "reward_usd" TEXT
,    "credits_added" TEXT
,    "error" TEXT
,    "code" TEXT
,    "source" TEXT
,    "inviter_name" TEXT
,    "message" TEXT
,    "choice" TEXT
,    "chat" TEXT
,    "enabled" TEXT
,    "invite_discount" TEXT
,    "ids" TEXT
);

-- Entidad RECONSTRUIDA: flujo_trabajo (8 campos en spec)
CREATE TABLE IF NOT EXISTS "flujo_trabajo" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "workflows" TEXT
,    "workflow" TEXT
,    "ok" TEXT
,    "error" TEXT
,    "issues" TEXT
,    "capabilities" TEXT
,    "run" TEXT
,    "reused" TEXT
);

-- Entidad RECONSTRUIDA: accion_programada (3 campos en spec)
CREATE TABLE IF NOT EXISTS "accion_programada" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "device_id" TEXT
,    "ok" INTEGER
,    "summary" TEXT
);

-- Entidad RECONSTRUIDA: diseno_overlay (21 campos en spec)
CREATE TABLE IF NOT EXISTS "diseno_overlay" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "title" TEXT
,    "ok" INTEGER
,    "templates" TEXT
,    "srcdoc" TEXT
,    "sessionId" TEXT
,    "mime" TEXT
,    "data_b64" TEXT
,    "label" TEXT
,    "asset" TEXT
,    "elements" TEXT
,    "ids" TEXT
,    "designs" TEXT
,    "widgets" TEXT
,    "serverNow" TEXT
,    "requests" TEXT
,    "clientId" TEXT
,    "error" TEXT
,    "result" TEXT
);

-- Entidad RECONSTRUIDA: plantilla_diseno (21 campos en spec)
CREATE TABLE IF NOT EXISTS "plantilla_diseno" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "title" TEXT
,    "ok" INTEGER
,    "templates" TEXT
,    "srcdoc" TEXT
,    "sessionId" TEXT
,    "mime" TEXT
,    "data_b64" TEXT
,    "label" TEXT
,    "asset" TEXT
,    "elements" TEXT
,    "ids" TEXT
,    "designs" TEXT
,    "widgets" TEXT
,    "serverNow" TEXT
,    "requests" TEXT
,    "clientId" TEXT
,    "error" TEXT
,    "result" TEXT
);

-- Entidad RECONSTRUIDA: widget (7 campos en spec)
CREATE TABLE IF NOT EXISTS "widget" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "ok" TEXT
,    "widgets" TEXT
,    "error" TEXT
,    "type" TEXT
,    "config" TEXT
,    "widget" TEXT
,    "serverNow" TEXT
);

-- Entidad RECONSTRUIDA: pista_musica (10 campos en spec)
CREATE TABLE IF NOT EXISTS "pista_musica" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "tracks" TEXT
,    "track_ids" TEXT
,    "url" TEXT
,    "images" TEXT
,    "query" TEXT
,    "exclude" TEXT
,    "ok" TEXT
,    "videoId" TEXT
,    "title" TEXT
,    "candidates" TEXT
);

-- Entidad RECONSTRUIDA: integracion (6 campos en spec)
CREATE TABLE IF NOT EXISTS "integracion" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "muted" INTEGER
,    "enabled" INTEGER
,    "channel_username" TEXT
,    "text" TEXT
,    "platform" TEXT
,    "username" TEXT
);

-- Entidad RECONSTRUIDA: moderacion (0 campos en spec)
CREATE TABLE IF NOT EXISTS "moderacion" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
);

-- Entidad RECONSTRUIDA: notificacion (6 campos en spec)
CREATE TABLE IF NOT EXISTS "notificacion" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "notifications" TEXT
,    "ok" TEXT
,    "error" TEXT
,    "preferences" TEXT
,    "preference" TEXT
,    "message" TEXT
);

-- Entidad RECONSTRUIDA: turno_chat (7 campos en spec)
CREATE TABLE IF NOT EXISTS "turno_chat" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "turnId" TEXT
,    "seconds" REAL
,    "clientId" TEXT
,    "duration_ms" TEXT
,    "file" TEXT
,    "ok" TEXT
,    "text" TEXT
);

-- Entidad RECONSTRUIDA: job_orquestador (32 campos en spec)
CREATE TABLE IF NOT EXISTS "job_orquestador" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "text" TEXT
,    "turn_id" TEXT
,    "obs_context" TEXT
,    "obs_agent_context" TEXT
,    "pending_action" TEXT
,    "frontal_ack_text" TEXT
,    "resume_job_id" TEXT
,    "origin" TEXT
,    "role" TEXT
,    "kind" TEXT
,    "purpose" TEXT
,    "job" TEXT
,    "payload" TEXT
,    "status" TEXT
,    "execution_mode" TEXT
,    "obs_job_id" TEXT
,    "report" TEXT
,    "assistant_reply" TEXT
,    "assistant_reply_tts" TEXT
,    "music_state" TEXT
,    "youtube_job_id" TEXT
,    "desktop_job_id" TEXT
,    "ok" TEXT
,    "assistant_settings" TEXT
,    "streamer_profile" TEXT
,    "community_profile" TEXT
,    "user_profile" TEXT
,    "short_term_context" TEXT
,    "dexter_context" TEXT
,    "execution_history" TEXT
,    "feature_discovery" TEXT
,    "stream_manager" TEXT
);

-- Entidad RECONSTRUIDA: saludo (2 campos en spec)
CREATE TABLE IF NOT EXISTS "saludo" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "greeting" TEXT
,    "reason" TEXT
);

-- Entidad RECONSTRUIDA: ajustes_asistente (3 campos en spec)
CREATE TABLE IF NOT EXISTS "ajustes_asistente" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "ok" TEXT
,    "assistant_settings" TEXT
,    "settings" TEXT
);

-- Entidad RECONSTRUIDA: diagnostico (11 campos en spec)
CREATE TABLE IF NOT EXISTS "diagnostico" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "session_id" TEXT
,    "log_gzip_b64" TEXT
,    "app_version" TEXT
,    "platform" TEXT
,    "os_version" TEXT
,    "arch" TEXT
,    "note" TEXT
,    "ok" TEXT
,    "error" TEXT
);

-- Entidad RECONSTRUIDA: feedback (12 campos en spec)
CREATE TABLE IF NOT EXISTS "feedback" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "ok" TEXT
,    "brief" TEXT
,    "reason" TEXT
,    "available" TEXT
,    "done" TEXT
,    "version" TEXT
,    "prefill" TEXT
,    "credits" TEXT
,    "reward_usd" TEXT
,    "credits_added" TEXT
,    "error" TEXT
);

-- Entidad RECONSTRUIDA: fundador (1 campos en spec)
CREATE TABLE IF NOT EXISTS "fundador" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "username" TEXT
);

-- Entidad RECONSTRUIDA: partida_juego (8 campos en spec)
CREATE TABLE IF NOT EXISTS "partida_juego" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "ok" TEXT
,    "board" TEXT
,    "difficulty" TEXT
,    "run_id" TEXT
,    "score" REAL
,    "shots" REAL
,    "best" TEXT
,    "improved" TEXT
);

-- Entidad RECONSTRUIDA: sesion_realtime (49 campos en spec)
CREATE TABLE IF NOT EXISTS "sesion_realtime" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "ok" TEXT
,    "assistant_settings" TEXT
,    "streamer_profile" TEXT
,    "community_profile" TEXT
,    "user_profile" TEXT
,    "short_term_context" TEXT
,    "dexter_context" TEXT
,    "execution_history" TEXT
,    "feature_discovery" TEXT
,    "stream_manager" TEXT
,    "client_secret" TEXT
,    "value" TEXT
,    "reason" TEXT
,    "model" TEXT
,    "request_id" TEXT
,    "input_audio_seconds" REAL
,    "tap_input_audio_seconds" REAL
,    "output_audio_seconds" REAL
,    "text_input_events" REAL
,    "screen_watch_output_audio_seconds" REAL
,    "screen_watch_text_input_events" REAL
,    "web_search_calls" REAL
,    "x_search_calls" REAL
,    "code_execution_calls" REAL
,    "collections_search_calls" REAL
,    "attachment_search_calls" REAL
,    "error" TEXT
);

-- Entidad RECONSTRUIDA: release_updater (15 campos en spec)
CREATE TABLE IF NOT EXISTS "release_updater" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "install_id" TEXT
,    "app_version" TEXT
,    "platform" TEXT
,    "arch" TEXT
,    "channel" TEXT
,    "events" TEXT
,    "version" TEXT
,    "files" TEXT
,    "path" TEXT
,    "sha512" TEXT
,    "schema" TEXT
,    "main_hash" TEXT
,    "commit" TEXT
);

-- Entidad RECONSTRUIDA: chat_assist (9 campos en spec)
CREATE TABLE IF NOT EXISTS "chat_assist" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "expected_revision" REAL
,    "patch" TEXT
,    "scope" TEXT
,    "request_id" TEXT
,    "feature" TEXT
,    "paused" INTEGER
,    "device_id" TEXT
,    "state" TEXT
,    "reason" TEXT
);

-- Entidad RECONSTRUIDA: panel_stream (3 campos en spec)
CREATE TABLE IF NOT EXISTS "panel_stream" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "topics" TEXT
,    "text" TEXT
,    "platform" TEXT
);

-- Entidad RECONSTRUIDA: gestor_stream (12 campos en spec)
CREATE TABLE IF NOT EXISTS "gestor_stream" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "snapshot" TEXT
,    "ok" TEXT
,    "stream_manager" TEXT
,    "prep" TEXT
,    "event" TEXT
,    "speak" TEXT
,    "reason" TEXT
,    "error" TEXT
,    "intro" TEXT
);

-- Entidad RECONSTRUIDA: analisis_vision (10 campos en spec)
CREATE TABLE IF NOT EXISTS "analisis_vision" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "image_base64" TEXT
,    "mime_type" TEXT
,    "question" TEXT
,    "ok" TEXT
,    "description" TEXT
,    "error" TEXT
,    "session_id" TEXT
,    "app" TEXT
,    "title" TEXT
);

-- Entidad RECONSTRUIDA: wakeword_evento (8 campos en spec)
CREATE TABLE IF NOT EXISTS "wakeword_evento" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "audio_wav_b64" TEXT
,    "kind" TEXT
,    "prompt" TEXT
,    "score" REAL
,    "peak" REAL
,    "mic_label" TEXT
,    "consent_version" TEXT
,    "ok" TEXT
);

-- Entidad RECONSTRUIDA: accion_proactiva (6 campos en spec)
CREATE TABLE IF NOT EXISTS "accion_proactiva" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "apps" TEXT
,    "music" TEXT
,    "obs" TEXT
,    "screenshot_data_url" TEXT
);

-- Entidad RECONSTRUIDA: migracion_beta (3 campos en spec)
CREATE TABLE IF NOT EXISTS "migracion_beta" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
,    "ok" TEXT
,    "state" TEXT
,    "retry" INTEGER
);

-- Tablas propias del clon (no del contrato; documentadas en README.md).

CREATE TABLE IF NOT EXISTS recursos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kind TEXT NOT NULL,
    resource_id TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}',
    UNIQUE(kind, resource_id)
);
CREATE TABLE IF NOT EXISTS tickets_sse (
    ticket TEXT PRIMARY KEY,
    device_id TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    usado INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS eventos_telemetria (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fuente TEXT NOT NULL,
    cuerpo TEXT NOT NULL,
    recibido_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE TABLE IF NOT EXISTS planes_billing (
    plan TEXT PRIMARY KEY,
    precio_mensual_usd INTEGER NOT NULL,
    precio_anual_mensual_usd INTEGER NOT NULL,
    trial_dias INTEGER NOT NULL DEFAULT 3
);
CREATE TABLE IF NOT EXISTS suscripciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_ref TEXT NOT NULL DEFAULT 'dev',
    plan TEXT NOT NULL DEFAULT 'free',
    estado TEXT NOT NULL DEFAULT 'activa',
    trial_ends_at TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    data TEXT NOT NULL DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS dev_tokens (
    token_sha256 TEXT PRIMARY KEY,
    creado_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE TABLE IF NOT EXISTS oauth_state (
    state TEXT PRIMARY KEY,
    provider TEXT NOT NULL,
    creado_at REAL NOT NULL
);

-- Planes verificados en la web (dexter-web): Free $0, Standard $24, Pro $54, MAX $180/mes;
-- anual -20% ($19/$43/$144); trial 3 dias.
INSERT OR IGNORE INTO planes_billing (plan, precio_mensual_usd, precio_anual_mensual_usd, trial_dias) VALUES ('free', 0, 0, 3);
INSERT OR IGNORE INTO planes_billing (plan, precio_mensual_usd, precio_anual_mensual_usd, trial_dias) VALUES ('standard', 24, 19, 3);
INSERT OR IGNORE INTO planes_billing (plan, precio_mensual_usd, precio_anual_mensual_usd, trial_dias) VALUES ('pro', 54, 43, 3);
INSERT OR IGNORE INTO planes_billing (plan, precio_mensual_usd, precio_anual_mensual_usd, trial_dias) VALUES ('max', 180, 144, 3);

-- TOTAL: 39 tablas de entidades + 7 tablas del clon; 308 columnas tipadas.