"""Monitores: layout (posição, área de trabalho, DPI), modo de vídeo atual, Hz máximo e troca de Hz.

Lógica pura no topo (testável). Abaixo, chamadas à API de vídeo do Windows via ctypes:
EnumDisplayMonitors/GetMonitorInfoW, EnumDisplayDevicesW, EnumDisplaySettingsExW, ChangeDisplaySettingsExW e
QueryDisplayConfig/DisplayConfigGetDeviceInfo (nome comercial do monitor)."""
from __future__ import annotations

import ctypes
from dataclasses import dataclass

from .win import BOOL, DWORD, FUNCTYPE, HDC, HMONITOR, HWND, LONG, LPARAM, RECT, SHORT, UINT, WORD, fn


# ---------------------------------------------------------------- lógica pura
@dataclass(frozen=True)
class Modo:
    largura: int
    altura: int
    bits: int
    hz: int
    entrelacado: bool = False


def hz_maximo(modos: list[Modo], atual: Modo) -> int:
    """Maior Hz disponível na mesma resolução e profundidade de cor do modo atual (sem modos entrelaçados)."""
    candidatos = [m.hz for m in modos
                  if (m.largura, m.altura, m.bits) == (atual.largura, atual.altura, atual.bits)
                  and not m.entrelacado and m.hz > 1]   # 0 e 1 significam "padrão do hardware"
    return max(candidatos + [atual.hz])


def abaixo_do_maximo(hz: int, maximo: int) -> bool:
    """1 Hz de diferença não conta: 59 e 60 Hz são o mesmo modo na prática (59,94 Hz arredondado)."""
    return hz > 1 and maximo - hz >= 2


@dataclass
class Tela:
    dispositivo: str          # \\.\DISPLAY1
    nome: str                 # nome amigável (ex.: "VG27AQ") ou genérico
    largura: int
    altura: int
    hz: int
    hz_max: int
    x: int = 0
    y: int = 0
    principal: bool = False

    @property
    def abaixo(self) -> bool:
        return abaixo_do_maximo(self.hz, self.hz_max)


# ---------------------------------------------------------------- estruturas do Windows
class MONITORINFOEXW(ctypes.Structure):
    _fields_ = [("cbSize", DWORD), ("rcMonitor", RECT), ("rcWork", RECT), ("dwFlags", DWORD),
                ("szDevice", ctypes.c_wchar * 32)]


class DISPLAY_DEVICEW(ctypes.Structure):
    _fields_ = [("cb", DWORD), ("DeviceName", ctypes.c_wchar * 32), ("DeviceString", ctypes.c_wchar * 128),
                ("StateFlags", DWORD), ("DeviceID", ctypes.c_wchar * 128), ("DeviceKey", ctypes.c_wchar * 128)]


class DEVMODEW(ctypes.Structure):
    _fields_ = [("dmDeviceName", ctypes.c_wchar * 32), ("dmSpecVersion", WORD), ("dmDriverVersion", WORD),
                ("dmSize", WORD), ("dmDriverExtra", WORD), ("dmFields", DWORD),
                ("dmPositionX", LONG), ("dmPositionY", LONG), ("dmDisplayOrientation", DWORD),
                ("dmDisplayFixedOutput", DWORD),
                ("dmColor", SHORT), ("dmDuplex", SHORT), ("dmYResolution", SHORT), ("dmTTOption", SHORT),
                ("dmCollate", SHORT), ("dmFormName", ctypes.c_wchar * 32), ("dmLogPixels", WORD),
                ("dmBitsPerPel", DWORD), ("dmPelsWidth", DWORD), ("dmPelsHeight", DWORD), ("dmDisplayFlags", DWORD),
                ("dmDisplayFrequency", DWORD), ("dmICMMethod", DWORD), ("dmICMIntent", DWORD),
                ("dmMediaType", DWORD), ("dmDitherType", DWORD), ("dmReserved1", DWORD), ("dmReserved2", DWORD),
                ("dmPanningWidth", DWORD), ("dmPanningHeight", DWORD)]


class LUID(ctypes.Structure):
    _fields_ = [("LowPart", DWORD), ("HighPart", LONG)]


class DISPLAYCONFIG_DEVICE_INFO_HEADER(ctypes.Structure):
    _fields_ = [("type", DWORD), ("size", DWORD), ("adapterId", LUID), ("id", DWORD)]


class DISPLAYCONFIG_SOURCE_DEVICE_NAME(ctypes.Structure):
    _fields_ = [("header", DISPLAYCONFIG_DEVICE_INFO_HEADER), ("viewGdiDeviceName", ctypes.c_wchar * 32)]


class DISPLAYCONFIG_TARGET_DEVICE_NAME(ctypes.Structure):
    _fields_ = [("header", DISPLAYCONFIG_DEVICE_INFO_HEADER), ("flags", DWORD), ("outputTechnology", DWORD),
                ("edidManufactureId", WORD), ("edidProductCodeId", WORD), ("connectorInstance", DWORD),
                ("monitorFriendlyDeviceName", ctypes.c_wchar * 64), ("monitorDevicePath", ctypes.c_wchar * 128)]


class DISPLAYCONFIG_PATH_INFO(ctypes.Structure):
    _fields_ = [("srcAdapter", LUID), ("srcId", DWORD), ("srcModeIdx", DWORD), ("srcFlags", DWORD),
                ("tgtAdapter", LUID), ("tgtId", DWORD), ("tgtModeIdx", DWORD), ("tecnologia", DWORD),
                ("rotacao", DWORD), ("escala", DWORD), ("hzNum", DWORD), ("hzDen", DWORD), ("scan", DWORD),
                ("disponivel", BOOL), ("tgtFlags", DWORD), ("flags", DWORD)]


ENUM_CURRENT_SETTINGS = 0xFFFFFFFF
DISPLAY_DEVICE_ATTACHED_TO_DESKTOP = 0x1
DISPLAY_DEVICE_PRIMARY_DEVICE = 0x4
DM_INTERLACED = 0x2
DM_DISPLAYFREQUENCY = 0x400000
CDS_UPDATEREGISTRY = 0x1
CDS_TEST = 0x2
DISP_CHANGE_SUCCESSFUL = 0
MONITORINFOF_PRIMARY = 0x1
QDC_ONLY_ACTIVE_PATHS = 0x2
DISPLAYCONFIG_DEVICE_INFO_GET_SOURCE_NAME = 1
DISPLAYCONFIG_DEVICE_INFO_GET_TARGET_NAME = 2
MDT_EFFECTIVE_DPI = 0

MONITORENUMPROC = FUNCTYPE(BOOL, HMONITOR, HDC, ctypes.POINTER(RECT), LPARAM)


# ---------------------------------------------------------------- layout dos monitores
def layout_atual() -> list[dict]:
    """[{x, y, largura, altura, trabalho, dpi, principal, dispositivo}] de cada monitor ligado."""
    res: list[dict] = []
    info_fn = fn("user32", "GetMonitorInfoW", BOOL, HMONITOR, ctypes.POINTER(MONITORINFOEXW))

    def cada(hmon, _hdc, _rc, _lp):
        mi = MONITORINFOEXW()
        mi.cbSize = ctypes.sizeof(MONITORINFOEXW)
        if info_fn(hmon, ctypes.byref(mi)):
            x, y, larg, alt = mi.rcMonitor.tupla()
            dpi = 96
            try:
                dx, dy = UINT(), UINT()
                fn("shcore", "GetDpiForMonitor", ctypes.c_long, HMONITOR, ctypes.c_int, ctypes.POINTER(UINT),
                   ctypes.POINTER(UINT))(hmon, MDT_EFFECTIVE_DPI, ctypes.byref(dx), ctypes.byref(dy))
                dpi = int(dx.value) or 96
            except (OSError, AttributeError):
                pass
            res.append({"x": x, "y": y, "largura": larg, "altura": alt, "trabalho": list(mi.rcWork.tupla()),
                        "dpi": dpi, "principal": bool(mi.dwFlags & MONITORINFOF_PRIMARY),
                        "dispositivo": mi.szDevice})
        return True

    cb = MONITORENUMPROC(cada)
    fn("user32", "EnumDisplayMonitors", BOOL, HDC, ctypes.POINTER(RECT), MONITORENUMPROC, LPARAM)(None, None, cb, 0)
    return res


# ---------------------------------------------------------------- modos e Hz
def _enum_dispositivo(nome: str | None, i: int) -> DISPLAY_DEVICEW | None:
    dd = DISPLAY_DEVICEW()
    dd.cb = ctypes.sizeof(DISPLAY_DEVICEW)
    ok = fn("user32", "EnumDisplayDevicesW", BOOL, ctypes.c_wchar_p, DWORD, ctypes.POINTER(DISPLAY_DEVICEW), DWORD)(
        nome, i, ctypes.byref(dd), 0)
    return dd if ok else None


def _modo(dispositivo: str, indice: int) -> DEVMODEW | None:
    dm = DEVMODEW()
    dm.dmSize = ctypes.sizeof(DEVMODEW)
    ok = fn("user32", "EnumDisplaySettingsExW", BOOL, ctypes.c_wchar_p, DWORD, ctypes.POINTER(DEVMODEW), DWORD)(
        dispositivo, indice, ctypes.byref(dm), 0)
    return dm if ok else None


def _para_modo(dm: DEVMODEW) -> Modo:
    return Modo(dm.dmPelsWidth, dm.dmPelsHeight, dm.dmBitsPerPel, dm.dmDisplayFrequency,
                bool(dm.dmDisplayFlags & DM_INTERLACED))


def modos(dispositivo: str) -> list[Modo]:
    res, i = [], 0
    while i < 5000:
        dm = _modo(dispositivo, i)
        if dm is None:
            break
        res.append(_para_modo(dm))
        i += 1
    return res


def nomes_comerciais() -> dict[str, str]:
    """{"\\\\.\\DISPLAY1": "VG27AQ", ...} — pelo QueryDisplayConfig. Vazio se o Windows não informar."""
    res: dict[str, str] = {}
    try:
        n_caminhos, n_modos = UINT(), UINT()
        if fn("user32", "GetDisplayConfigBufferSizes", ctypes.c_long, UINT, ctypes.POINTER(UINT), ctypes.POINTER(UINT))(
                QDC_ONLY_ACTIVE_PATHS, ctypes.byref(n_caminhos), ctypes.byref(n_modos)) != 0:
            return res
        caminhos = (DISPLAYCONFIG_PATH_INFO * max(1, n_caminhos.value))()
        modos_buf = (ctypes.c_byte * (64 * max(1, n_modos.value)))()   # DISPLAYCONFIG_MODE_INFO tem 64 bytes
        if fn("user32", "QueryDisplayConfig", ctypes.c_long, UINT, ctypes.POINTER(UINT), ctypes.c_void_p,
              ctypes.POINTER(UINT), ctypes.c_void_p, ctypes.c_void_p)(
                QDC_ONLY_ACTIVE_PATHS, ctypes.byref(n_caminhos), caminhos, ctypes.byref(n_modos), modos_buf, None) != 0:
            return res
        info = fn("user32", "DisplayConfigGetDeviceInfo", ctypes.c_long, ctypes.c_void_p)
        for p in caminhos[:n_caminhos.value]:
            fonte = DISPLAYCONFIG_SOURCE_DEVICE_NAME()
            fonte.header = DISPLAYCONFIG_DEVICE_INFO_HEADER(DISPLAYCONFIG_DEVICE_INFO_GET_SOURCE_NAME,
                                                            ctypes.sizeof(fonte), p.srcAdapter, p.srcId)
            alvo = DISPLAYCONFIG_TARGET_DEVICE_NAME()
            alvo.header = DISPLAYCONFIG_DEVICE_INFO_HEADER(DISPLAYCONFIG_DEVICE_INFO_GET_TARGET_NAME,
                                                           ctypes.sizeof(alvo), p.tgtAdapter, p.tgtId)
            if info(ctypes.byref(fonte)) == 0 and info(ctypes.byref(alvo)) == 0 and alvo.monitorFriendlyDeviceName:
                res[fonte.viewGdiDeviceName] = alvo.monitorFriendlyDeviceName
    except (OSError, AttributeError):
        pass
    return res


def listar() -> list[Tela]:
    """Monitores ligados à área de trabalho, com Hz atual e o máximo na resolução atual."""
    comerciais = nomes_comerciais()
    res, i = [], 0
    while i < 32:
        dd = _enum_dispositivo(None, i)
        i += 1
        if dd is None:
            break
        if not dd.StateFlags & DISPLAY_DEVICE_ATTACHED_TO_DESKTOP:
            continue
        dm = _modo(dd.DeviceName, ENUM_CURRENT_SETTINGS)
        if dm is None:
            continue
        atual = _para_modo(dm)
        monitor = _enum_dispositivo(dd.DeviceName, 0)
        nome = comerciais.get(dd.DeviceName) or (monitor.DeviceString if monitor else "") or dd.DeviceString
        res.append(Tela(dd.DeviceName, nome, atual.largura, atual.altura, atual.hz, hz_maximo(modos(dd.DeviceName), atual),
                        dm.dmPositionX, dm.dmPositionY, bool(dd.StateFlags & DISPLAY_DEVICE_PRIMARY_DEVICE)))
    return sorted(res, key=lambda t: (not t.principal, t.x, t.y))


def trocar_hz(dispositivo: str, hz: int, permanente: bool) -> tuple[bool, int]:
    """Muda só a taxa de atualização. Testa antes (CDS_TEST); se o teste falhar, não insiste.
    permanente=False: muda só agora (some ao reiniciar). permanente=True: grava no registro do Windows."""
    dm = _modo(dispositivo, ENUM_CURRENT_SETTINGS)
    if dm is None:
        return False, -1
    dm.dmDisplayFrequency = int(hz)
    dm.dmFields = DM_DISPLAYFREQUENCY
    mudar = fn("user32", "ChangeDisplaySettingsExW", ctypes.c_long, ctypes.c_wchar_p, ctypes.POINTER(DEVMODEW), HWND,
               DWORD, ctypes.c_void_p)
    r = mudar(dispositivo, ctypes.byref(dm), None, CDS_TEST, None)
    if r != DISP_CHANGE_SUCCESSFUL:
        return False, r
    r = mudar(dispositivo, ctypes.byref(dm), None, CDS_UPDATEREGISTRY if permanente else 0, None)
    return r == DISP_CHANGE_SUCCESSFUL, r
