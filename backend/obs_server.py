#!/usr/bin/env python3
"""Servidor obs-websocket v5 local (B264, G-24) para el clon de Dexter.

Dexter se conecta a OBS por ``ws://127.0.0.1:4455`` con el cliente
``obs-websocket-js`` EMPAQUETADO en su main.js (asar, extraido en
~/workspace/dexter-forense/extraido/exe-asar/dist-electron/main.js):

- main.js:1342 ``connect(n = "ws://127.0.0.1:4455", ...)`` (default del
  cliente obs-websocket-js); main.js:6389 ``jv = "ws://127.0.0.1:4455"``
  (default del OBSBridge de Dexter, usado cuando no hay config guardada).
- main.js:2569 ``M(this, "protocol", "obswebsocket.msgpack")``: el cliente
  empaquetado es la variante MSGPACK (clase WV): los mensajes van
  codificados en msgpack, NO en JSON. El servidor debe negociar el
  subprotocolo ``obswebsocket.msgpack`` en el handshake WS y hablar
  msgpack en ambos sentidos.
- main.js:18820-18860 ``OBSBridge.connect``: ``new jV()`` (cliente
  msgpack), ``r.connect(url, password, {rpcVersion: 1,
  eventSubscriptions: kg.All | kg.InputVolumeMeters |
  kg.SceneItemTransformChanged})`` = 2047 | 65536 | 524288 = 591871;
  tras conectar exige ``obsWebSocketVersion`` mayor >= 5 (del Hello).
- main.js:2957-3040 ``t6()`` (snapshot): la bateria de llamadas que
  Dexter hace nada mas conectar: GetVersion, GetVideoSettings,
  GetStreamStatus, GetRecordStatus, GetReplayBufferStatus,
  GetVirtualCamStatus, GetStats, GetInputKindList,
  GetSourceFilterKindList, GetTransitionKindList, GetSceneTransitionList,
  GetCurrentSceneTransition, GetProfileList, GetSceneCollectionList,
  GetStudioModeEnabled, GetInputList, GetSceneList,
  GetStreamServiceSettings; por escena GetSceneItemList; por input
  GetInputSettings + GetSourceFilterList; por input de audio
  GetInputVolume, GetInputMute, GetInputAudioMonitorType,
  GetInputAudioBalance, GetInputAudioSyncOffset; sonda de monitores
  RemoveInput/CreateInput/GetInputPropertiesListPropertyItems
  (``monitor_id``); audio: GetInputPropertiesListPropertyItems
  (``device_id``).
- main.js:18984-18986 ``attachClientListeners``: Dexter reenvia al
  renderer estos eventos (lista completa): CurrentProgramSceneChanged,
  CurrentPreviewSceneChanged, StudioModeStateChanged, SceneCreated,
  SceneRemoved, SceneNameChanged, SceneListChanged, SceneItemCreated,
  SceneItemRemoved, SceneItemEnableStateChanged, SceneItemLockStateChanged,
  SceneItemTransformChanged, SceneItemListReindexed, InputCreated,
  InputRemoved, InputNameChanged, InputSettingsChanged,
  InputMuteStateChanged, InputVolumeChanged, InputAudioBalanceChanged,
  InputAudioSyncOffsetChanged, InputAudioMonitorTypeChanged,
  InputVolumeMeters, SourceFilterCreated, SourceFilterRemoved,
  SourceFilterEnableStateChanged, SourceFilterSettingsChanged,
  SourceFilterListReindexed, SourceFilterNameChanged,
  StreamStateChanged, RecordStateChanged, ReplayBufferStateChanged,
  ReplayBufferSaved, VirtualcamStateChanged,
  CurrentSceneTransitionChanged, CurrentSceneTransitionDurationChanged,
  SceneTransitionStarted, SceneTransitionEnded, ProfileListChanged,
  CurrentProfileChanged, SceneCollectionListChanged,
  CurrentSceneCollectionChanged.
- main.js:3913 ``Y()`` (dispatch de herramientas del agente, via
  ``Oq``/``G$``): escrituras que Dexter puede emitir: SetCurrentProgramScene,
  SetCurrentPreviewScene, StartStream, StopStream, StartRecord,
  StopRecord, PauseRecord, ResumeRecord, StartReplayBuffer,
  StopReplayBuffer, SaveReplayBuffer, StartVirtualCam, StopVirtualCam,
  SetSceneItemEnabled, SetSceneItemTransform, SetSceneItemIndex,
  SetSceneItemLocked, RemoveSceneItem, CreateScene, RemoveScene,
  SetSceneName, SetSceneIndex, CreateInput, RemoveInput, SetInputSettings,
  SetInputName, SetInputVolume, SetInputMute, ToggleInputMute,
  SetInputAudioMonitorType, SetInputAudioBalance, SetInputAudioSyncOffset,
  SetVideoSettings, SetStudioModeEnabled, TriggerStudioModeTransition,
  SetCurrentSceneTransition, SetCurrentSceneTransitionDuration,
  CreateSourceFilter, RemoveSourceFilter, SetSourceFilterEnabled,
  SetSourceFilterIndex, TriggerMediaInputAction, TriggerHotkeyByName,
  PressInputPropertiesButton, CreateSceneItem; lecturas: GetVersion,
  GetVideoSettings, GetSourceScreenshot, GetInputVolume, GetHotkeyList,
  GetCurrentProgramScene, GetInputList, GetInputKindList.
- main.js:17827/17861/17150: GetSourceActive {sourceUuid};
  main.js:17164: GetSourceScreenshot {sourceUuid, imageFormat: "png",
  imageWidth, imageHeight} -> {imageData (base64 PNG)}.
- main.js:18732: health-check tras conectar: ``await n.call("GetVersion")``.
- main.js:6269: GetProfileParameter {parameterCategory, parameterName}.

Protocolo obs-websocket v5 (opcodes): 0 Hello, 1 Identify, 2 Identified,
3 Reidentify, 5 Event, 6 Request, 7 RequestResponse, 8 RequestBatch,
9 RequestBatchResponse. Sin password configurada el Hello NO lleva
``authentication`` y el cliente identifica sin auth (el clon no pone
password: OBS real sin password se comporta igual).

Valores de estado: MOCK documentado (no observados en vivo: nunca ha
habido un OBS real conectado en las capturas). Una escena "Escena",
sin inputs, stream/record parados, canvas 1920x1080@60. Los valores
que Dexter lee para el snapshot (obsVersion, obsWebSocketVersion,
platform, currentProfileName, currentSceneCollectionName) se devuelven
con esa forma; ``obsWebSocketVersion`` es "5.5.0" (mayor >= 5, como
exige connect()).

Solo stdlib. Uso::

    python3 obs_server.py [--port 4455] [--host 127.0.0.1]
    # o desde server.py: python3 server.py --port 18080 --with-obs

v171 (AutoBlur / lado OBS): GetSourceFilterKindList anuncia gpu_delay
y obs_composite_blur (+ compressor_filter, unico kind literal del
cliente); GetSourceFilter + GetSourceFilterDefaultSettings +
SetSourceFilterSettings implementados (persistencia + eventos
SourceFilterSettingsChanged / SourceFilterEnableStateChanged /
SourceFilterCreated / SourceFilterRemoved); CreateSourceFilter persiste
filterSettings; SetSourceFilterEnabled persiste filterEnabled;
SetSourceFilterIndex reordena; SetInputSettings respeta overlay
(true = fusionar, false = reemplazar); GetSourceScreenshot sirve un
frame SINTETICO documentado a las dimensiones pedidas (PNG stdlib;
JPEG/WebP solo si PIL esta disponible, si no PNG). filterKind exacto
del cliente: obs_composite_blur; defaults del plugin DERIVADOS, no
verificados contra un OBS real. v567 medido en VM: OBS >=32
(32.2.2) + Composite Blur 1.6.1 legacy registra
obs_composite_blur (32 kinds, CreateSourceFilter 100),
Pixelate blur_algorithm=3 verificado visual; Gaussian/Box/
Kawase negro en llvmpipe NO VERIFICADO GPU. En OBS 30.0.2 el
plugin no registra el filtro (ABI 424>408, 607).
G-24 NO se cierra con esto: falta el handshake contra el cliente REAL
de Dexter (main.js empaquetado, no ejecutable fuera de Electron sin
extraer el bundle) y la verificacion contra OBS real. Verificado con
cliente de pruebas Python que reproduce el protocolo msgpack +
opcodes (tests/test_obs_server.py).
"""

import argparse
import base64
import hashlib
import json
import socket
import struct
import threading
import time
import uuid
import zlib

OBS_WS_PORT = 4455
OBS_WS_HOST = "127.0.0.1"
SUBPROTOCOL = "obswebsocket.msgpack"
OBS_VERSION = "31.0.0"
OBS_WEBSOCKET_VERSION = "5.5.0"
RPC_VERSION = 1
PLATFORM = "windows"
PLATFORM_DESCRIPTION = "Windows"

# PNG 1x1 transparente (para GetSourceScreenshot sin escena real).
PNG_1X1_B64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)

# Codigos de estado de respuesta (obs-websocket v5): 100 exito.
STATUS_OK = 100
STATUS_NOT_FOUND = 600  # recurso no encontrado (input/escena/filtro)
STATUS_NOT_IMPLEMENTED = 601  # tipo de request no implementado en el clon


# ---------------------------------------------------------------- msgpack
def mp_encode(obj):
    """Codifica un valor Python a msgpack (subconjunto suficiente para
    obs-websocket: nil, bool, int, float, str, bytes, list, dict)."""
    if obj is None:
        return b"\xc0"
    if obj is True:
        return b"\xc3"
    if obj is False:
        return b"\xc2"
    if isinstance(obj, int):
        if 0 <= obj <= 127:
            return bytes([obj])
        if -32 <= obj < 0:
            return bytes([obj & 0xFF])
        if 0 <= obj <= 0xFF:
            return b"\xcc" + bytes([obj])
        if 0 <= obj <= 0xFFFF:
            return b"\xcd" + struct.pack(">H", obj)
        if 0 <= obj <= 0xFFFFFFFF:
            return b"\xce" + struct.pack(">I", obj)
        if 0 <= obj <= 0xFFFFFFFFFFFFFFFF:
            return b"\xcf" + struct.pack(">Q", obj)
        if -128 <= obj < 0:
            return b"\xd0" + struct.pack("b", obj)
        if -32768 <= obj < 0:
            return b"\xd1" + struct.pack(">h", obj)
        if -2147483648 <= obj < 0:
            return b"\xd2" + struct.pack(">i", obj)
        return b"\xd3" + struct.pack(">q", obj)
    if isinstance(obj, float):
        return b"\xcb" + struct.pack(">d", obj)
    if isinstance(obj, (bytes, bytearray)):
        b = bytes(obj)
        if len(b) <= 0xFF:
            return b"\xc4" + bytes([len(b)]) + b
        if len(b) <= 0xFFFF:
            return b"\xc5" + struct.pack(">H", len(b)) + b
        return b"\xc6" + struct.pack(">I", len(b)) + b
    if isinstance(obj, str):
        b = obj.encode("utf-8")
        if len(b) <= 31:
            return bytes([0xA0 | len(b)]) + b
        if len(b) <= 0xFF:
            return b"\xd9" + bytes([len(b)]) + b
        if len(b) <= 0xFFFF:
            return b"\xda" + struct.pack(">H", len(b)) + b
        return b"\xdb" + struct.pack(">I", len(b)) + b
    if isinstance(obj, (list, tuple)):
        n = len(obj)
        if n <= 15:
            head = bytes([0x90 | n])
        elif n <= 0xFFFF:
            head = b"\xdc" + struct.pack(">H", n)
        else:
            head = b"\xdd" + struct.pack(">I", n)
        return head + b"".join(mp_encode(x) for x in obj)
    if isinstance(obj, dict):
        n = len(obj)
        if n <= 15:
            head = bytes([0x80 | n])
        elif n <= 0xFFFF:
            head = b"\xde" + struct.pack(">H", n)
        else:
            head = b"\xdf" + struct.pack(">I", n)
        out = [head]
        for k, v in obj.items():
            out.append(mp_encode(k))
            out.append(mp_encode(v))
        return b"".join(out)
    raise TypeError(f"msgpack: tipo no soportado {type(obj)!r}")


class _MPDecoder:
    def __init__(self, buf):
        self.buf = buf
        self.pos = 0

    def _read(self, n):
        if self.pos + n > len(self.buf):
            raise ValueError("msgpack: buffer truncado")
        out = self.buf[self.pos:self.pos + n]
        self.pos += n
        return out

    def decode(self):
        b = self._read(1)[0]
        if b <= 0x7F:
            return b
        if 0xE0 <= b <= 0xFF:
            return b - 256
        if 0xA0 <= b <= 0xBF:
            return self._read(b & 0x1F).decode("utf-8")
        if 0x90 <= b <= 0x9F:
            return [self.decode() for _ in range(b & 0x0F)]
        if 0x80 <= b <= 0x8F:
            return {self.decode(): self.decode() for _ in range(b & 0x0F)}
        if b == 0xC0:
            return None
        if b == 0xC2:
            return False
        if b == 0xC3:
            return True
        if b == 0xC4:
            return self._read(self._read(1)[0])
        if b == 0xC5:
            return self._read(struct.unpack(">H", self._read(2))[0])
        if b == 0xC6:
            return self._read(struct.unpack(">I", self._read(4))[0])
        if b == 0xCA:
            return struct.unpack(">f", self._read(4))[0]
        if b == 0xCB:
            return struct.unpack(">d", self._read(8))[0]
        if b == 0xCC:
            return self._read(1)[0]
        if b == 0xCD:
            return struct.unpack(">H", self._read(2))[0]
        if b == 0xCE:
            return struct.unpack(">I", self._read(4))[0]
        if b == 0xCF:
            return struct.unpack(">Q", self._read(8))[0]
        if b == 0xD0:
            return struct.unpack("b", self._read(1))[0]
        if b == 0xD1:
            return struct.unpack(">h", self._read(2))[0]
        if b == 0xD2:
            return struct.unpack(">i", self._read(4))[0]
        if b == 0xD3:
            return struct.unpack(">q", self._read(8))[0]
        if b == 0xD9:
            return self._read(self._read(1)[0]).decode("utf-8")
        if b == 0xDA:
            return self._read(struct.unpack(">H", self._read(2))[0]).decode("utf-8")
        if b == 0xDB:
            return self._read(struct.unpack(">I", self._read(4))[0]).decode("utf-8")
        if b == 0xDC:
            return [self.decode() for _ in range(struct.unpack(">H", self._read(2))[0])]
        if b == 0xDD:
            return [self.decode() for _ in range(struct.unpack(">I", self._read(4))[0])]
        if b == 0xDE:
            return {self.decode(): self.decode()
                    for _ in range(struct.unpack(">H", self._read(2))[0])}
        if b == 0xDF:
            return {self.decode(): self.decode()
                    for _ in range(struct.unpack(">I", self._read(4))[0])}
        raise ValueError(f"msgpack: byte no soportado 0x{b:02x}")


def mp_decode(buf):
    """Decodifica UN valor msgpack; devuelve (valor, bytes_consumidos)."""
    d = _MPDecoder(buf)
    v = d.decode()
    return v, d.pos


# ---------------------------------------------------------------- estado
class ObsState:
    """Estado mock de un OBS vacio: una escena, sin inputs."""

    def __init__(self):
        self.scene_uuid = str(uuid.uuid4())
        self.scenes = [{"sceneName": "Escena", "sceneUuid": self.scene_uuid,
                        "sceneIndex": 0}]
        self.current_program = "Escena"
        self.current_preview = None
        self.studio_mode = False
        self.streaming = False
        self.recording = False
        self.recording_paused = False
        self.replay_buffer = False
        self.virtual_cam = False
        self.inputs = {}  # inputName -> dict(inputUuid, inputKind, inputSettings, ...)
        self.filters = {}  # sourceName -> [filtros]
        self.stream_started_at = None
        self.record_started_at = None
        self.stream_bytes = 0
        self.stream_frames = 0
        self.stream_skipped = 0

    def scene_names(self):
        return [s["sceneName"] for s in self.scenes]

    def scene_by_name(self, name):
        for s in self.scenes:
            if s["sceneName"] == name:
                return s
        return None

    def scene_by_uuid(self, uid):
        for s in self.scenes:
            if s["sceneUuid"] == uid:
                return s
        return None


OBS_FILTER_DEFAULTS = {
    "gpu_delay": {"delay_ms": 0},
    "obs_composite_blur": {
        "blur_algorithm": 3, "blur_type": 1, "kawase_passes": 8,
        "pixelate_type": 0, "radius": 8, "effect_mask": 0,
        "effect_mask_source_filter_list": 0,
        "effect_mask_source_filter_multiplier": 1,
        "effect_mask_source_invert": False},
    "compressor_filter": {},
}


def _find_filter(state, d):
    """Filtro por (sourceName, filterName) o None."""
    name = d.get("sourceName", "")
    fname = d.get("filterName", "")
    for f in state.filters.get(name, []):
        if f.get("filterName") == fname:
            return f
    return None


def _png_bytes(width: int, height: int) -> bytes:
    """Frame SINTETICO documentado (PNG, stdlib): degradado + rectangulo
    central oscuro. Determinista; NO es un frame real de OBS."""
    w, h = max(1, width), max(1, height)
    r_row = bytes((x * 255 // max(1, w - 1)) for x in range(w))
    x0, x1 = w * 2 // 5, w * 3 // 5
    y0, y1 = h * 2 // 5, h * 3 // 5
    rows = bytearray()
    for y in range(h):
        g = y * 255 // max(1, h - 1)
        row = bytearray(3 * w)
        row[0::3] = r_row
        row[1::3] = bytes([g]) * w
        row[2::3] = bytes([128]) * w
        if y0 <= y < y1:
            row[3 * x0:3 * x1] = bytes([32, 32, 32]) * (x1 - x0)
        rows += b"\x00" + bytes(row)
    raw = zlib.compress(bytes(rows), 6)

    def _chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", raw) + _chunk(b"IEND", b""))


def _screenshot_data(d: dict) -> str:
    """data URI del frame sintetico a las dimensiones pedidas.
    imageFormat png -> PNG; jpg/jpeg/webp -> PIL si esta disponible,
    si no PNG (desviacion documentada)."""
    w = d.get("imageWidth") or 1920
    h = d.get("imageHeight") or 1080
    try:
        w, h = int(w), int(h)
    except (TypeError, ValueError):
        w, h = 1920, 1080
    w, h = max(1, min(1920, w)), max(1, min(1080, h))
    fmt = str(d.get("imageFormat") or "png").lower()
    q = d.get("imageCompressionQuality")
    try:
        q = int(q)
    except (TypeError, ValueError):
        q = 75
    q = max(1, min(100, q))
    png = _png_bytes(w, h)
    if fmt in ("jpg", "jpeg", "webp"):
        try:
            import io as _io
            from PIL import Image as _Image
            img = _Image.open(_io.BytesIO(png)).convert("RGB")
            buf = _io.BytesIO()
            if fmt == "webp":
                img.save(buf, format="WEBP", quality=q)
                return ("data:image/webp;base64,"
                        + base64.b64encode(buf.getvalue()).decode())
            img.save(buf, format="JPEG", quality=q)
            return ("data:image/jpeg;base64,"
                    + base64.b64encode(buf.getvalue()).decode())
        except Exception:  # noqa: BLE001 - sin PIL: PNG documentado
            pass
    return "data:image/png;base64," + base64.b64encode(png).decode()


def _err(code, comment):
    return ({"result": False, "code": code, "comment": comment}, {})


def _ok(data=None):
    return {"result": True, "code": STATUS_OK}, (data if data is not None else {})


def handle_request(state, request_type, request_data):
    """Responde a un request obs-websocket v5. Devuelve
    (requestStatus, responseData). Solo stdlib; los datos son mock
    documentados (ver docstring del modulo)."""
    d = request_data or {}
    if request_type == "GetVersion":
        return _ok({
            "obsVersion": OBS_VERSION,
            "obsWebSocketVersion": OBS_WEBSOCKET_VERSION,
            "rpcVersion": RPC_VERSION,
            "availableRequests": sorted(_IMPLEMENTED),
            "supportedImageFormats": ["png", "jpg", "jpeg", "bmp", "webp"],
            "platform": PLATFORM,
            "platformDescription": PLATFORM_DESCRIPTION,
        })
    if request_type == "GetVideoSettings":
        return _ok({"fpsNumerator": 60, "fpsDenominator": 1,
                    "baseWidth": 1920, "baseHeight": 1080,
                    "outputWidth": 1920, "outputHeight": 1080})
    if request_type == "SetVideoSettings":
        return _ok({})
    if request_type == "GetStreamStatus":
        return _ok({"outputActive": state.streaming,
                    "outputReconnecting": False,
                    "outputTimecode": "00:00:00.000",
                    "outputDuration": 0,
                    "outputCongestion": 0.0,
                    "outputBytes": state.stream_bytes,
                    "outputSkippedFrames": state.stream_skipped,
                    "outputTotalFrames": state.stream_frames,
                    "outputState": ("OBS_WEBSOCKET_OUTPUT_STARTED"
                                    if state.streaming
                                    else "OBS_WEBSOCKET_OUTPUT_STOPPED")})
    if request_type == "StartStream":
        state.streaming = True
        state.stream_started_at = time.time()
        s, dd = _ok({})
        return s, dd, "StreamStateChanged", {
            "outputActive": True,
            "outputState": "OBS_WEBSOCKET_OUTPUT_STARTED"}
    if request_type == "StopStream":
        state.streaming = False
        s, dd = _ok({})
        return s, dd, "StreamStateChanged", {
            "outputActive": False,
            "outputState": "OBS_WEBSOCKET_OUTPUT_STOPPED"}
    if request_type == "GetRecordStatus":
        return _ok({"outputActive": state.recording,
                    "outputPaused": state.recording_paused,
                    "outputTimecode": "00:00:00.000",
                    "outputDuration": 0,
                    "outputBytes": 0,
                    "outputState": ("OBS_WEBSOCKET_OUTPUT_STARTED"
                                    if state.recording
                                    else "OBS_WEBSOCKET_OUTPUT_STOPPED"),
                    "outputPath": ""})
    if request_type == "StartRecord":
        state.recording = True
        state.recording_paused = False
        s, dd = _ok({})
        return s, dd, "RecordStateChanged", {
            "outputActive": True,
            "outputState": "OBS_WEBSOCKET_OUTPUT_STARTED",
            "outputPath": ""}
    if request_type == "StopRecord":
        state.recording = False
        state.recording_paused = False
        s, dd = _ok({})
        return s, dd, "RecordStateChanged", {
            "outputActive": False,
            "outputState": "OBS_WEBSOCKET_OUTPUT_STOPPED",
            "outputPath": ""}
    if request_type == "PauseRecord":
        state.recording_paused = True
        return _ok({})
    if request_type == "ResumeRecord":
        state.recording_paused = False
        return _ok({})
    if request_type == "GetReplayBufferStatus":
        return _ok({"outputActive": state.replay_buffer})
    if request_type == "StartReplayBuffer":
        state.replay_buffer = True
        return _ok({})
    if request_type == "StopReplayBuffer":
        state.replay_buffer = False
        return _ok({})
    if request_type == "SaveReplayBuffer":
        return _ok({})
    if request_type == "GetVirtualCamStatus":
        return _ok({"outputActive": state.virtual_cam})
    if request_type == "StartVirtualCam":
        state.virtual_cam = True
        return _ok({})
    if request_type == "StopVirtualCam":
        state.virtual_cam = False
        return _ok({})
    if request_type == "GetStats":
        return _ok({"cpuUsage": 0.0, "memoryUsage": 0.0,
                    "availableDiskSpace": 107374182400,
                    "activeFps": 60.0, "averageFrameRenderTime": 0.0,
                    "renderSkippedFrames": 0, "outputSkippedFrames": 0,
                    "renderTotalFrames": 0, "outputTotalFrames": 0,
                    "webSocketSessionIncomingMessages": 0,
                    "webSocketSessionOutgoingMessages": 0})
    if request_type == "GetInputKindList":
        return _ok({"inputKinds": []})
    if request_type == "GetSourceFilterKindList":
        # v171: el cliente (snapshot t6) lee los kinds; el filtro de
        # AutoBlur es obs_composite_blur (kind exacto del cliente) y
        # la cadena de retardo usa gpu_delay (Render Delay 500 ms).
        # v490 patron hermano medido en OBS real 32.2.2 (VM): la lista
        # es de STRINGS (32 kinds con Composite Blur), no de objetos.
        return _ok({"sourceFilterKinds": [
            "gpu_delay", "obs_composite_blur", "compressor_filter"]})
    if request_type == "GetTransitionKindList":
        return _ok({"transitionKinds": [
            "cut_transition", "fade_transition"]})
    if request_type == "GetSceneTransitionList":
        return _ok({"currentSceneTransitionName": "Corte",
                    "currentSceneTransitionKind": "cut_transition",
                    "transitions": [
                        {"transitionName": "Corte",
                         "transitionKind": "cut_transition"},
                        {"transitionName": "Fundido",
                         "transitionKind": "fade_transition"}]})
    if request_type == "GetCurrentSceneTransition":
        return _ok({"transitionName": "Corte",
                    "transitionKind": "cut_transition",
                    "transitionDuration": 300})
    if request_type == "SetCurrentSceneTransition":
        return _ok({})
    if request_type == "SetCurrentSceneTransitionDuration":
        return _ok({})
    if request_type == "TriggerStudioModeTransition":
        return _ok({})
    if request_type == "GetProfileList":
        return _ok({"currentProfileName": "Sin título",
                    "profiles": ["Sin título"]})
    if request_type == "GetSceneCollectionList":
        return _ok({"currentSceneCollectionName": "Sin título",
                    "sceneCollections": ["Sin título"]})
    if request_type == "GetStudioModeEnabled":
        return _ok({"studioModeEnabled": state.studio_mode})
    if request_type == "SetStudioModeEnabled":
        state.studio_mode = bool(d.get("studioModeEnabled", False))
        return _ok({})
    if request_type == "GetInputList":
        return _ok({"inputs": [
            {"inputName": n, "inputUuid": v["inputUuid"],
             "inputKind": v["inputKind"], "unversionedInputKind": v["inputKind"]}
            for n, v in state.inputs.items()]})
    if request_type == "GetSceneList":
        return _ok({"currentProgramSceneName": state.current_program,
                    "currentProgramSceneUuid":
                        (state.scene_by_name(state.current_program) or {})
                        .get("sceneUuid", ""),
                    "currentPreviewSceneName": state.current_preview,
                    "currentPreviewSceneUuid": "",
                    "scenes": list(state.scenes)})
    if request_type == "GetCurrentProgramScene":
        s = state.scene_by_name(state.current_program)
        return _ok({"currentProgramSceneName": state.current_program,
                    "currentProgramSceneUuid": s["sceneUuid"] if s else ""})
    if request_type == "SetCurrentProgramScene":
        name = d.get("sceneName")
        s = state.scene_by_name(name) if name else None
        if s is None:
            return _err(STATUS_NOT_FOUND,
                        f"No scene was found by the name of `{name}`")
        state.current_program = name
        st, dd = _ok({})
        return st, dd, "CurrentProgramSceneChanged", {
            "sceneName": name, "sceneUuid": s["sceneUuid"]}
    if request_type == "SetCurrentPreviewScene":
        return _ok({})
    if request_type == "CreateScene":
        name = d.get("sceneName")
        if not name:
            return _err(STATUS_NOT_FOUND, "sceneName vacio")
        if state.scene_by_name(name):
            return _err(STATUS_NOT_FOUND,
                        f"Scene `{name}` ya existe")
        s = {"sceneName": name, "sceneUuid": str(uuid.uuid4()),
             "sceneIndex": len(state.scenes)}
        state.scenes.append(s)
        st, dd = _ok({})
        return st, dd, "SceneCreated", {
            "sceneName": name, "sceneUuid": s["sceneUuid"], "isGroup": False}
    if request_type == "RemoveScene":
        name = d.get("sceneName")
        s = state.scene_by_name(name) if name else None
        if s is None:
            return _err(STATUS_NOT_FOUND,
                        f"No scene was found by the name of `{name}`")
        state.scenes.remove(s)
        if state.current_program == name and state.scenes:
            state.current_program = state.scenes[0]["sceneName"]
        st, dd = _ok({})
        return st, dd, "SceneRemoved", {
            "sceneName": name, "sceneUuid": s["sceneUuid"], "isGroup": False}
    if request_type == "SetSceneName":
        s = state.scene_by_name(d.get("sceneName"))
        if s is None:
            return _err(STATUS_NOT_FOUND, "escena no encontrada")
        s["sceneName"] = d.get("newSceneName", s["sceneName"])
        return _ok({})
    if request_type == "SetSceneIndex":
        return _ok({})
    if request_type == "GetSceneItemList":
        return _ok({"sceneItems": []})
    if request_type == "CreateSceneItem":
        return _ok({"sceneItemId": 1})
    if request_type == "RemoveSceneItem":
        return _ok({})
    if request_type == "SetSceneItemEnabled":
        return _ok({})
    if request_type == "SetSceneItemLocked":
        return _ok({})
    if request_type == "SetSceneItemIndex":
        return _ok({})
    if request_type == "SetSceneItemTransform":
        return _ok({})
    if request_type == "GetStreamServiceSettings":
        return _ok({"streamServiceType": "rtmp_common",
                    "streamServiceSettings": {"service": "", "server": ""}})
    if request_type == "GetInputSettings":
        inp = _find_input(state, d)
        if inp is None:
            return _err(STATUS_NOT_FOUND,
                        "No source was found")
        return _ok({"inputSettings": inp.get("inputSettings", {}),
                    "inputKind": inp["inputKind"]})
    if request_type == "SetInputSettings":
        inp = _find_input(state, d)
        if inp is None:
            return _err(STATUS_NOT_FOUND,
                        "No source was found")
        # v171: overlay=true fusiona sobre los settings existentes
        # (semantica obs-websocket v5); sin overlay se reemplazan.
        nuevo = d.get("inputSettings", {})
        if d.get("overlay") is True and isinstance(
                inp.get("inputSettings"), dict) and isinstance(nuevo, dict):
            inp["inputSettings"] = {**inp["inputSettings"], **nuevo}
        else:
            inp["inputSettings"] = nuevo
        return _ok({})
    if request_type == "CreateInput":
        name = d.get("inputName")
        kind = d.get("inputKind", "unknown")
        if not name:
            return _err(STATUS_NOT_FOUND, "inputName vacio")
        state.inputs[name] = {"inputUuid": str(uuid.uuid4()),
                              "inputKind": kind,
                              "inputSettings": d.get("inputSettings", {}),
                              "inputVolumeDb": 0.0, "inputVolumeMul": 1.0,
                              "inputMuted": False}
        st, dd = _ok({"sceneItemId": 1})
        return st, dd, "InputCreated", {
            "sceneName": d.get("sceneName", ""),
            "sceneUuid": "", "inputName": name,
            "inputUuid": state.inputs[name]["inputUuid"],
            "inputKind": kind, "unversionedInputKind": kind}
    if request_type == "RemoveInput":
        name = d.get("inputName")
        if name in state.inputs:
            del state.inputs[name]
            st, dd = _ok({})
            return st, dd, "InputRemoved", {"inputName": name}
        # Dexter lo llama en modo best-effort (.catch(() => {})) para
        # limpiar la sonda __dexter_monitor_probe__: idempotente.
        return _ok({})
    if request_type == "SetInputName":
        inp = _find_input(state, d)
        if inp is None:
            return _err(STATUS_NOT_FOUND,
                        "No source was found")
        return _ok({})
    if request_type == "GetInputVolume":
        inp = _find_input(state, d)
        if inp is None:
            return _err(STATUS_NOT_FOUND,
                        "No source was found")
        return _ok({"inputVolumeMul": inp.get("inputVolumeMul", 1.0),
                    "inputVolumeDb": inp.get("inputVolumeDb", 0.0)})
    if request_type == "SetInputVolume":
        inp = _find_input(state, d)
        if inp is None:
            return _err(STATUS_NOT_FOUND,
                        "No source was found")
        if "inputVolumeMul" in d:
            inp["inputVolumeMul"] = d["inputVolumeMul"]
        if "inputVolumeDb" in d:
            inp["inputVolumeDb"] = d["inputVolumeDb"]
        return _ok({})
    if request_type == "GetInputMute":
        inp = _find_input(state, d)
        if inp is None:
            return _err(STATUS_NOT_FOUND,
                        "No source was found")
        return _ok({"inputMuted": inp.get("inputMuted", False)})
    if request_type == "SetInputMute":
        inp = _find_input(state, d)
        if inp is None:
            return _err(STATUS_NOT_FOUND,
                        "No source was found")
        inp["inputMuted"] = bool(d.get("inputMuted", False))
        return _ok({})
    if request_type == "ToggleInputMute":
        inp = _find_input(state, d)
        if inp is None:
            return _err(STATUS_NOT_FOUND,
                        "No source was found")
        inp["inputMuted"] = not inp.get("inputMuted", False)
        return _ok({"inputMuted": inp["inputMuted"]})
    if request_type == "GetInputAudioMonitorType":
        return _ok({"monitorType": "OBS_MONITORING_TYPE_NONE"})
    if request_type == "SetInputAudioMonitorType":
        return _ok({})
    if request_type == "GetInputAudioBalance":
        return _ok({"inputAudioBalance": 0.5})
    if request_type == "SetInputAudioBalance":
        return _ok({})
    if request_type == "GetInputAudioSyncOffset":
        return _ok({"inputAudioSyncOffset": 0})
    if request_type == "SetInputAudioSyncOffset":
        return _ok({})
    if request_type == "GetSourceFilterList":
        name = d.get("sourceName", "")
        return _ok({"filters": state.filters.get(name, [])})
    if request_type == "GetSourceFilter":
        f = _find_filter(state, d)
        if f is None:
            return _err(STATUS_NOT_FOUND, "No filter was found")
        return _ok({"filterName": f["filterName"],
                    "filterKind": f["filterKind"],
                    "filterIndex": f["filterIndex"],
                    "filterEnabled": f["filterEnabled"],
                    "filterSettings": dict(f.get("filterSettings", {}))})
    if request_type == "GetSourceFilterDefaultSettings":
        kind = d.get("filterKind", "")
        if kind not in OBS_FILTER_DEFAULTS:
            return _err(STATUS_NOT_FOUND, "Unknown filter kind")
        return _ok({"defaultFilterSettings":
                    dict(OBS_FILTER_DEFAULTS[kind])})
    if request_type == "CreateSourceFilter":
        name = d.get("sourceName", "")
        settings = d.get("filterSettings")
        f = {"filterName": d.get("filterName", ""),
             "filterKind": d.get("filterKind", ""),
             "filterIndex": len(state.filters.get(name, [])),
             "filterEnabled": True,
             "filterSettings": dict(settings) if isinstance(settings, dict) else {}}
        state.filters.setdefault(name, []).append(f)
        st, dd = _ok({})
        return st, dd, "SourceFilterCreated", {
            "sourceName": name, "filterName": f["filterName"],
            "filterKind": f["filterKind"], "filterIndex": f["filterIndex"],
            "filterEnabled": True, "filterSettings": dict(f["filterSettings"])}
    if request_type == "RemoveSourceFilter":
        f = _find_filter(state, d)
        if f is None:
            return _err(STATUS_NOT_FOUND, "No filter was found")
        state.filters[d.get("sourceName", "")].remove(f)
        for i, x in enumerate(state.filters.get(d.get("sourceName", ""), [])):
            x["filterIndex"] = i
        st, dd = _ok({})
        return st, dd, "SourceFilterRemoved", {
            "sourceName": d.get("sourceName", ""),
            "filterName": d.get("filterName", "")}
    if request_type == "SetSourceFilterEnabled":
        f = _find_filter(state, d)
        if f is None:
            return _err(STATUS_NOT_FOUND, "No filter was found")
        f["filterEnabled"] = bool(d.get("filterEnabled", False))
        st, dd = _ok({})
        return st, dd, "SourceFilterEnableStateChanged", {
            "sourceName": d.get("sourceName", ""),
            "filterName": d.get("filterName", ""),
            "filterEnabled": f["filterEnabled"]}
    if request_type == "SetSourceFilterIndex":
        f = _find_filter(state, d)
        if f is None:
            return _err(STATUS_NOT_FOUND, "No filter was found")
        lst = state.filters.get(d.get("sourceName", ""), [])
        lst.remove(f)
        idx = d.get("filterIndex", len(lst))
        try:
            idx = int(idx)
        except (TypeError, ValueError):
            idx = len(lst)
        idx = max(0, min(len(lst), idx))
        lst.insert(idx, f)
        for i, x in enumerate(lst):
            x["filterIndex"] = i
        return _ok({})
    if request_type == "SetSourceFilterSettings":
        f = _find_filter(state, d)
        if f is None:
            return _err(STATUS_NOT_FOUND, "No filter was found")
        nuevo = d.get("filterSettings", {})
        if not isinstance(nuevo, dict):
            nuevo = {}
        # overlay=true fusiona; sin overlay reemplaza (v5).
        if d.get("overlay") is True:
            f["filterSettings"] = {**f.get("filterSettings", {}), **nuevo}
        else:
            f["filterSettings"] = dict(nuevo)
        st, dd = _ok({})
        return st, dd, "SourceFilterSettingsChanged", {
            "sourceName": d.get("sourceName", ""),
            "filterName": d.get("filterName", ""),
            "filterSettings": dict(f["filterSettings"])}
    if request_type == "GetInputPropertiesListPropertyItems":
        # Dexter: monitor_id (sonda de monitores) y device_id (audio).
        # Sin inputs reales: lista vacia (el snapshot cae al fallback
        # de displays de Electron, main.js:3125).
        return _ok({"propertyItems": []})
    if request_type == "GetSourceActive":
        uid = d.get("sourceUuid", "")
        s = state.scene_by_uuid(uid)
        if s is not None:
            return _ok({"videoActive": True, "videoShowing": True})
        for v in state.inputs.values():
            if v["inputUuid"] == uid:
                return _ok({"videoActive": True, "videoShowing": True})
        return _err(STATUS_NOT_FOUND,
                    "No source was found")
    if request_type == "GetSourceScreenshot":
        # v171: frame SINTETICO documentado (antes PNG 1x1). Sin OBS
        # real no hay frame; el sintetico permite probar el pipeline
        # (screenshot -> relay -> overlay) sin inventar detecciones.
        return _ok({"imageData": _screenshot_data(d)})
    if request_type == "GetHotkeyList":
        return _ok({"hotkeys": []})
    if request_type == "TriggerHotkeyByName":
        return _ok({})
    if request_type == "TriggerMediaInputAction":
        return _ok({})
    if request_type == "PressInputPropertiesButton":
        return _ok({})
    if request_type == "GetMonitorList":
        return _ok({"monitors": [
            {"monitorIndex": 0, "monitorName": "Monitor 1",
             "monitorWidth": 1920, "monitorHeight": 1080,
             "monitorPositionX": 0, "monitorPositionY": 0}]})
    if request_type == "GetProfileParameter":
        return _ok({"parameterValue": "", "defaultParameterValue": ""})
    return _err(STATUS_NOT_IMPLEMENTED,
                f"Request type no implementado en el clon: {request_type}")


def _find_input(state, d):
    name = d.get("inputName")
    if name and name in state.inputs:
        return state.inputs[name]
    uid = d.get("inputUuid")
    if uid:
        for v in state.inputs.values():
            if v["inputUuid"] == uid:
                return v
    return None


_IMPLEMENTED = {
    "GetVersion", "GetVideoSettings", "SetVideoSettings",
    "GetStreamStatus", "StartStream", "StopStream",
    "GetRecordStatus", "StartRecord", "StopRecord",
    "PauseRecord", "ResumeRecord",
    "GetReplayBufferStatus", "StartReplayBuffer", "StopReplayBuffer",
    "SaveReplayBuffer",
    "GetVirtualCamStatus", "StartVirtualCam", "StopVirtualCam",
    "GetStats", "GetInputKindList", "GetSourceFilterKindList",
    "GetTransitionKindList", "GetSceneTransitionList",
    "GetCurrentSceneTransition", "SetCurrentSceneTransition",
    "SetCurrentSceneTransitionDuration", "TriggerStudioModeTransition",
    "GetProfileList", "GetSceneCollectionList",
    "GetStudioModeEnabled", "SetStudioModeEnabled",
    "GetInputList", "GetSceneList", "GetCurrentProgramScene",
    "SetCurrentProgramScene", "SetCurrentPreviewScene",
    "CreateScene", "RemoveScene", "SetSceneName", "SetSceneIndex",
    "GetSceneItemList", "CreateSceneItem", "RemoveSceneItem",
    "SetSceneItemEnabled", "SetSceneItemLocked", "SetSceneItemIndex",
    "SetSceneItemTransform",
    "GetStreamServiceSettings",
    "GetInputSettings", "SetInputSettings", "CreateInput", "RemoveInput",
    "SetInputName", "GetInputVolume", "SetInputVolume",
    "GetInputMute", "SetInputMute", "ToggleInputMute",
    "GetInputAudioMonitorType", "SetInputAudioMonitorType",
    "GetInputAudioBalance", "SetInputAudioBalance",
    "GetInputAudioSyncOffset", "SetInputAudioSyncOffset",
    "GetSourceFilterList", "GetSourceFilter",
    "GetSourceFilterDefaultSettings",
    "CreateSourceFilter", "RemoveSourceFilter",
    "SetSourceFilterEnabled", "SetSourceFilterIndex",
    "SetSourceFilterSettings",
    "GetInputPropertiesListPropertyItems",
    "GetSourceActive", "GetSourceScreenshot",
    "GetHotkeyList", "TriggerHotkeyByName", "TriggerMediaInputAction",
    "PressInputPropertiesButton", "GetMonitorList", "GetProfileParameter",
}


# ---------------------------------------------------------------- websocket
def _ws_accept(key):
    guid = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
    return base64.b64encode(
        hashlib.sha1((key + guid).encode()).digest()).decode()


def _recv_exact(conn, n):
    buf = b""
    while len(buf) < n:
        chunk = conn.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("socket cerrado")
        buf += chunk
    return buf


def _read_frame(conn):
    """Lee un frame WS (cliente -> servidor, enmascarado). Devuelve
    (opcode, payload). Soporta fragmentacion (opcode 0) y longitudes
    126/127."""
    header = _recv_exact(conn, 2)
    fin = header[0] & 0x80
    opcode = header[0] & 0x0F
    masked = header[1] & 0x80
    length = header[1] & 0x7F
    if length == 126:
        length = struct.unpack(">H", _recv_exact(conn, 2))[0]
    elif length == 127:
        length = struct.unpack(">Q", _recv_exact(conn, 8))[0]
    mask = _recv_exact(conn, 4) if masked else None
    payload = _recv_exact(conn, length) if length else b""
    if mask:
        payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
    if not fin:
        # Continuacion: acumular hasta FIN.
        data = payload
        while True:
            op2, part = _read_frame(conn)
            data += part
            if op2 != 0:
                break
        return opcode, data
    return opcode, payload


def _send_frame(conn, opcode, payload):
    header = bytes([0x80 | opcode])
    n = len(payload)
    if n <= 125:
        header += bytes([n])
    elif n <= 0xFFFF:
        header += bytes([126]) + struct.pack(">H", n)
    else:
        header += bytes([127]) + struct.pack(">Q", n)
    conn.sendall(header + payload)


def _send_msg(conn, msg):
    _send_frame(conn, 2, mp_encode(msg))  # opcode 2 = binario (msgpack)


def _handle_client(conn, addr, state, stop_event):
    try:
        req = b""
        while b"\r\n\r\n" not in req:
            chunk = conn.recv(4096)
            if not chunk:
                return
            req += chunk
            if len(req) > 65536:
                return
        head = req.split(b"\r\n\r\n", 1)[0].decode("latin-1")
        lines = head.split("\r\n")
        headers = {}
        for line in lines[1:]:
            if ":" in line:
                k, v = line.split(":", 1)
                headers[k.strip().lower()] = v.strip()
        key = headers.get("sec-websocket-key", "")
        proto = headers.get("sec-websocket-protocol", "")
        # El cliente pide obswebsocket.msgpack; sin ese subprotocolo
        # el cliente rechaza la conexion ("Server sent no subprotocol"
        # / "invalid subprotocol", main.js:1439-1441).
        offered = [p.strip() for p in proto.split(",")] if proto else []
        if SUBPROTOCOL not in offered:
            conn.sendall(b"HTTP/1.1 400 Bad Request\r\nContent-Length: 0\r\n\r\n")
            return
        accept = _ws_accept(key)
        resp = ("HTTP/1.1 101 Switching Protocols\r\n"
                "Upgrade: websocket\r\n"
                "Connection: Upgrade\r\n"
                f"Sec-WebSocket-Accept: {accept}\r\n"
                f"Sec-WebSocket-Protocol: {SUBPROTOCOL}\r\n\r\n")
        conn.sendall(resp.encode())
        # op 0 Hello (sin authentication: sin password).
        _send_msg(conn, {"op": 0, "d": {
            "obsWebSocketVersion": OBS_WEBSOCKET_VERSION,
            "rpcVersion": RPC_VERSION}})
        identified = False
        subscriptions = 0
        while not stop_event.is_set():
            opcode, payload = _read_frame(conn)
            if opcode == 8:  # Close
                _send_frame(conn, 8, payload)
                return
            if opcode == 9:  # Ping -> Pong
                _send_frame(conn, 10, payload)
                continue
            if opcode not in (1, 2):
                continue
            try:
                msg, _ = mp_decode(payload)
            except Exception:
                continue
            if not isinstance(msg, dict):
                continue
            op = msg.get("op")
            d = msg.get("d") or {}
            if op == 1 and not identified:  # Identify
                subscriptions = d.get("eventSubscriptions", 0)
                identified = True
                _send_msg(conn, {"op": 2, "d": {
                    "negotiatedRpcVersion": RPC_VERSION}})
            elif op == 3 and identified:  # Reidentify
                _send_msg(conn, {"op": 2, "d": {
                    "negotiatedRpcVersion": RPC_VERSION}})
            elif op == 6 and identified:  # Request
                _serve_request(conn, state, d, subscriptions)
            elif op == 8 and identified:  # RequestBatch
                _serve_batch(conn, state, d, subscriptions)
    except (ConnectionError, OSError):
        return
    finally:
        try:
            conn.close()
        except OSError:
            pass


def _serve_request(conn, state, d, subscriptions):
    rid = d.get("requestId", "")
    rtype = d.get("requestType", "")
    rdata = d.get("requestData") or {}
    out = handle_request(state, rtype, rdata)
    status, data = out[0], out[1]
    event = out[2] if len(out) > 2 else None
    _send_msg(conn, {"op": 7, "d": {
        "requestId": rid, "requestType": rtype,
        "requestStatus": status, "responseData": data}})
    if event is not None and len(out) > 3:
        _send_event(conn, event, out[3], subscriptions)


def _serve_batch(conn, state, d, subscriptions):
    rid = d.get("requestId", "")
    results = []
    for req in d.get("requests", []):
        rtype = req.get("requestType", "")
        rdata = req.get("requestData") or {}
        out = handle_request(state, rtype, rdata)
        status, data = out[0], out[1]
        results.append({"requestId": req.get("requestId", ""),
                        "requestType": rtype,
                        "requestStatus": status,
                        "responseData": data})
        if len(out) > 2 and out[2] is not None and len(out) > 3:
            _send_event(conn, out[2], out[3], subscriptions)
    _send_msg(conn, {"op": 9, "d": {
        "requestId": rid, "results": results}})


def _send_event(conn, event_type, event_data, subscriptions):
    _send_msg(conn, {"op": 5, "d": {
        "eventType": event_type,
        "eventIntent": 0,
        "eventData": event_data}})


class ObsWebSocketServer:
    """Listener WS obs-websocket v5 en 127.0.0.1:4455 (o puerto dado)."""

    def __init__(self, host=OBS_WS_HOST, port=OBS_WS_PORT):
        self.host = host
        self.port = port
        self.state = ObsState()
        self.stop_event = threading.Event()
        self._sock = None
        self._thread = None

    def start(self):
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind((self.host, self.port))
        self._sock.listen(16)
        self._sock.settimeout(0.5)
        self.port = self._sock.getsockname()[1]
        self._thread = threading.Thread(target=self._serve, daemon=True,
                                        name="obs-websocket-v89")
        self._thread.start()
        return self

    def _serve(self):
        while not self.stop_event.is_set():
            try:
                conn, addr = self._sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            t = threading.Thread(target=_handle_client,
                                 args=(conn, addr, self.state, self.stop_event),
                                 daemon=True)
            t.start()

    def stop(self):
        self.stop_event.set()
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
        if self._thread is not None:
            self._thread.join(timeout=2)


def main():
    ap = argparse.ArgumentParser(description="Servidor obs-websocket v5 (B264, clon Dexter)")
    ap.add_argument("--host", default=OBS_WS_HOST)
    ap.add_argument("--port", type=int, default=OBS_WS_PORT)
    args = ap.parse_args()
    srv = ObsWebSocketServer(args.host, args.port).start()
    print(f"obs-websocket v5 (clon v89) en ws://{srv.host}:{srv.port} "
          f"[{SUBPROTOCOL}]", flush=True)
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        pass
    finally:
        srv.stop()


if __name__ == "__main__":
    main()
