"""COM mínimo (via ctypes) para ler e mudar a posição dos ícones da área de trabalho.

Usa só interfaces documentadas do Shell — nada de escrever na memória do Explorer:
  ShellWindows.FindWindowSW(CSIDL_DESKTOP) -> IServiceProvider -> IShellBrowser -> IShellView -> IFolderView(2)
Referência: série "Manipulating the positions of desktop icons" de Raymond Chen (The Old New Thing).

Toda interface obtida aqui é liberada (Release) num finally."""
from __future__ import annotations

import ctypes
from contextlib import contextmanager
from dataclasses import dataclass

from .win import FUNCTYPE, GUID, HRESULT, POINT, fn

# ---------------------------------------------------------------- identificadores
CLSID_ShellWindows = GUID.de("9BA05972-F6A8-11CF-A442-00A0C90A8F39")
IID_IShellWindows = GUID.de("85CB6900-4D95-11CF-960C-0080C7F4EE85")
IID_IServiceProvider = GUID.de("6D5140C1-7436-11CE-8034-00AA006009FA")
SID_STopLevelBrowser = GUID.de("4C96BE40-915C-11CF-99D3-00AA004AE837")
IID_IShellBrowser = GUID.de("000214E2-0000-0000-C000-000000000046")
IID_IFolderView = GUID.de("CDE725B0-CCC9-4519-917E-325D72FAB4CE")
IID_IFolderView2 = GUID.de("1AF3A467-214F-4298-908E-06B03E0B39F9")
IID_IShellFolder = GUID.de("000214E6-0000-0000-C000-000000000046")
IID_IEnumIDList = GUID.de("000214F2-0000-0000-C000-000000000046")

CLSCTX_ALL = 0x17
COINIT_APARTMENTTHREADED = 0x2
RPC_E_CHANGED_MODE = -2147417850   # 0x80010106: COM já iniciado em outro modo nesta thread (serve igual)
CSIDL_DESKTOP = 0
SWC_DESKTOP = 8
SWFO_NEEDDISPATCH = 1
VT_I4 = 3
SVGIO_ALLVIEW = 2
SVSI_POSITIONITEM = 0x80
SHGDN_NORMAL = 0
SHGDN_INFOLDER = 0x1
SHGDN_FORPARSING = 0x8000
FWF_AUTOARRANGE = 0x1
FWF_SNAPTOGRID = 0x80000

# índices nas vtables (ordem das declarações em shobjidl.h / exdisp.h)
QI, ADDREF, RELEASE = 0, 1, 2
SHELLWINDOWS_FINDWINDOWSW = 15
SERVICEPROVIDER_QUERYSERVICE = 3
SHELLBROWSER_QUERYACTIVESHELLVIEW = 15
FOLDERVIEW_GETFOLDER = 5
FOLDERVIEW_ITEMS = 8
FOLDERVIEW_GETITEMPOSITION = 11
FOLDERVIEW_SELECTANDPOSITIONITEMS = 16
FOLDERVIEW2_SETCURRENTFOLDERFLAGS = 24
FOLDERVIEW2_GETCURRENTFOLDERFLAGS = 25
SHELLFOLDER_GETDISPLAYNAMEOF = 11
ENUMIDLIST_NEXT = 3


class VARIANT(ctypes.Structure):
    """VARIANT simplificado (só VT_EMPTY e VT_I4). Tamanho >= o real; é sempre passado por ponteiro."""
    _fields_ = [("vt", ctypes.c_ushort), ("r1", ctypes.c_ushort), ("r2", ctypes.c_ushort), ("r3", ctypes.c_ushort),
                ("valor", ctypes.c_longlong), ("extra", ctypes.c_void_p)]


class _STRRET_U(ctypes.Union):
    _fields_ = [("pOleStr", ctypes.c_void_p), ("uOffset", ctypes.c_uint), ("cStr", ctypes.c_char * 260)]


class STRRET(ctypes.Structure):
    _fields_ = [("uType", ctypes.c_uint), ("u", _STRRET_U)]


class ErroShell(OSError):
    """A área de trabalho não respondeu (Explorer fechado, reiniciando, etc.)."""


# ---------------------------------------------------------------- objeto COM genérico
class Com:
    def __init__(self, ptr: int | None):
        if not ptr:
            raise ErroShell("ponteiro COM nulo")
        self.ptr = ptr

    def chamar(self, indice: int, argtypes: list, *args) -> int:
        vtbl = ctypes.cast(self.ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        prototipo = FUNCTYPE(HRESULT, ctypes.c_void_p, *argtypes)
        return prototipo(vtbl[indice])(self.ptr, *args)

    def consultar(self, iid: GUID) -> "Com":
        saida = ctypes.c_void_p()
        self.chamar(QI, [ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p)], ctypes.byref(iid), ctypes.byref(saida))
        return Com(saida.value)

    def liberar(self) -> None:
        if self.ptr:
            vtbl = ctypes.cast(self.ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
            FUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vtbl[RELEASE])(self.ptr)
            self.ptr = None


def _liberar(*objs) -> None:
    for o in objs:
        if o is not None:
            try:
                o.liberar()
            except OSError:
                pass


def iniciar_com() -> None:
    try:
        fn("ole32", "CoInitializeEx", HRESULT, ctypes.c_void_p, ctypes.c_uint32)(None, COINIT_APARTMENTTHREADED)
    except OSError as ex:
        if getattr(ex, "winerror", None) != RPC_E_CHANGED_MODE:
            raise


def _liberar_memoria(ptr) -> None:
    if ptr:
        fn("ole32", "CoTaskMemFree", None, ctypes.c_void_p)(ptr)


# ---------------------------------------------------------------- área de trabalho
@dataclass
class ItemBruto:
    id: str        # nome estável (SHGDN_INFOLDER | SHGDN_FORPARSING), ex.: "Steam.lnk" ou "::{645FF040-...}"
    nome: str      # nome mostrado ao usuário (SHGDN_NORMAL)
    x: int
    y: int


class AreaDeTrabalho:
    """Use com `with abrir() as area:` — tudo é liberado no fim."""

    def __init__(self, visao: Com, pasta: Com, visao2: Com | None):
        self.visao, self.pasta, self.visao2 = visao, pasta, visao2

    def _nome(self, pidl, flags: int) -> str:
        sr = STRRET()
        self.pasta.chamar(SHELLFOLDER_GETDISPLAYNAMEOF, [ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(STRRET)],
                          pidl, flags, ctypes.byref(sr))
        saida = ctypes.c_void_p()
        fn("shlwapi", "StrRetToStrW", HRESULT, ctypes.POINTER(STRRET), ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p))(
            ctypes.byref(sr), pidl, ctypes.byref(saida))
        try:
            return ctypes.wstring_at(saida.value) if saida.value else ""
        finally:
            _liberar_memoria(saida.value)

    def _pidls(self) -> list[int]:
        enum_ptr = ctypes.c_void_p()
        self.visao.chamar(FOLDERVIEW_ITEMS, [ctypes.c_uint, ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p)],
                          SVGIO_ALLVIEW, ctypes.byref(IID_IEnumIDList), ctypes.byref(enum_ptr))
        enum = Com(enum_ptr.value)
        pidls = []
        try:
            while True:
                pidl, n = ctypes.c_void_p(), ctypes.c_ulong()
                hr = enum.chamar(ENUMIDLIST_NEXT, [ctypes.c_ulong, ctypes.POINTER(ctypes.c_void_p),
                                                   ctypes.POINTER(ctypes.c_ulong)], 1, ctypes.byref(pidl), ctypes.byref(n))
                if hr != 0 or n.value == 0 or not pidl.value:
                    break
                pidls.append(pidl.value)
        finally:
            enum.liberar()
        return pidls

    def _com_pidls(self):
        """[(id, nome, pidl)] — os pidls precisam ser liberados com _soltar()."""
        res, vistos = [], {}
        for pidl in self._pidls():
            ident = self._nome(pidl, SHGDN_INFOLDER | SHGDN_FORPARSING)
            vistos[ident] = vistos.get(ident, 0) + 1
            if vistos[ident] > 1:   # mesmo nome na área de trabalho pessoal e na pública
                ident = f"{ident}#{vistos[ident]}"
            res.append((ident, self._nome(pidl, SHGDN_NORMAL), pidl))
        return res

    @staticmethod
    def _soltar(lista) -> None:
        for *_, pidl in lista:
            _liberar_memoria(pidl)

    def itens(self) -> list[ItemBruto]:
        lista = self._com_pidls()
        try:
            res = []
            for ident, nome, pidl in lista:
                pt = POINT()
                self.visao.chamar(FOLDERVIEW_GETITEMPOSITION, [ctypes.c_void_p, ctypes.POINTER(POINT)], pidl,
                                  ctypes.byref(pt))
                res.append(ItemBruto(ident, nome, pt.x, pt.y))
            return res
        finally:
            self._soltar(lista)

    def posicionar(self, posicoes: dict[str, tuple[int, int]]) -> int:
        """Move os ícones cujos ids estão em `posicoes`. Devolve quantos foram enviados ao Explorer."""
        lista = self._com_pidls()
        try:
            alvo = [(pidl, posicoes[ident]) for ident, _, pidl in lista if ident in posicoes]
            if not alvo:
                return 0
            n = len(alvo)
            apidl = (ctypes.c_void_p * n)(*[p for p, _ in alvo])
            apt = (POINT * n)(*[POINT(int(x), int(y)) for _, (x, y) in alvo])
            self.visao.chamar(FOLDERVIEW_SELECTANDPOSITIONITEMS,
                              [ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(POINT), ctypes.c_uint32],
                              n, apidl, apt, SVSI_POSITIONITEM)
            return n
        finally:
            self._soltar(lista)

    def opcoes(self) -> tuple[bool, bool] | None:
        """(organizar automaticamente, alinhar à grade) — None se o Windows não informar."""
        if not self.visao2:
            return None
        flags = ctypes.c_uint32()
        self.visao2.chamar(FOLDERVIEW2_GETCURRENTFOLDERFLAGS, [ctypes.POINTER(ctypes.c_uint32)], ctypes.byref(flags))
        return bool(flags.value & FWF_AUTOARRANGE), bool(flags.value & FWF_SNAPTOGRID)

    def definir_opcoes(self, auto: bool, grade: bool) -> None:
        if not self.visao2:
            raise ErroShell("IFolderView2 indisponível")
        valor = (FWF_AUTOARRANGE if auto else 0) | (FWF_SNAPTOGRID if grade else 0)
        self.visao2.chamar(FOLDERVIEW2_SETCURRENTFOLDERFLAGS, [ctypes.c_uint32, ctypes.c_uint32],
                           FWF_AUTOARRANGE | FWF_SNAPTOGRID, valor)


@contextmanager
def abrir():
    """Abre a visão de pasta da área de trabalho. Levanta ErroShell se o Explorer não responder."""
    iniciar_com()
    janelas = disp = provedor = navegador = visao_shell = visao = pasta = visao2 = None
    try:
        ptr = ctypes.c_void_p()
        fn("ole32", "CoCreateInstance", HRESULT, ctypes.POINTER(GUID), ctypes.c_void_p, ctypes.c_uint32,
           ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p))(
            ctypes.byref(CLSID_ShellWindows), None, CLSCTX_ALL, ctypes.byref(IID_IShellWindows), ctypes.byref(ptr))
        janelas = Com(ptr.value)

        loc, raiz = VARIANT(vt=VT_I4, valor=CSIDL_DESKTOP), VARIANT()
        hwnd, ptr = ctypes.c_long(), ctypes.c_void_p()
        janelas.chamar(SHELLWINDOWS_FINDWINDOWSW,
                       [ctypes.POINTER(VARIANT), ctypes.POINTER(VARIANT), ctypes.c_int, ctypes.POINTER(ctypes.c_long),
                        ctypes.c_int, ctypes.POINTER(ctypes.c_void_p)],
                       ctypes.byref(loc), ctypes.byref(raiz), SWC_DESKTOP, ctypes.byref(hwnd), SWFO_NEEDDISPATCH,
                       ctypes.byref(ptr))
        if not ptr.value:
            raise ErroShell("área de trabalho não encontrada")
        disp = Com(ptr.value)
        provedor = disp.consultar(IID_IServiceProvider)

        ptr = ctypes.c_void_p()
        provedor.chamar(SERVICEPROVIDER_QUERYSERVICE, [ctypes.POINTER(GUID), ctypes.POINTER(GUID),
                                                       ctypes.POINTER(ctypes.c_void_p)],
                        ctypes.byref(SID_STopLevelBrowser), ctypes.byref(IID_IShellBrowser), ctypes.byref(ptr))
        navegador = Com(ptr.value)

        ptr = ctypes.c_void_p()
        navegador.chamar(SHELLBROWSER_QUERYACTIVESHELLVIEW, [ctypes.POINTER(ctypes.c_void_p)], ctypes.byref(ptr))
        visao_shell = Com(ptr.value)
        visao = visao_shell.consultar(IID_IFolderView)

        ptr = ctypes.c_void_p()
        visao.chamar(FOLDERVIEW_GETFOLDER, [ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p)],
                     ctypes.byref(IID_IShellFolder), ctypes.byref(ptr))
        pasta = Com(ptr.value)
        try:
            visao2 = visao.consultar(IID_IFolderView2)
        except OSError:
            visao2 = None
        yield AreaDeTrabalho(visao, pasta, visao2)
    except ErroShell:
        raise
    except OSError as ex:
        raise ErroShell(str(ex)) from ex
    finally:
        _liberar(visao2, pasta, visao, visao_shell, navegador, provedor, disp, janelas)
