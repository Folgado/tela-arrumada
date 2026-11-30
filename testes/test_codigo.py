"""Verificações estáticas das regras de casa, idioma e importação sem Windows."""
import ast
import re
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVOS = sorted([*(RAIZ / "tela").rglob("*.py"), RAIZ / "tela_arrumada.pyw"])
CHAMADAS_DE_PROCESSO = {"run", "Popen", "call", "check_call", "check_output"}


def arvore(arq: Path) -> ast.AST:
    return ast.parse(arq.read_text(encoding="utf-8"), filename=str(arq))


class Idioma(unittest.TestCase):
    def test_todo_t_tem_as_duas_linguas(self):
        problemas = []
        for arq in ARQUIVOS:
            for no in ast.walk(arvore(arq)):
                if isinstance(no, ast.Call) and isinstance(no.func, ast.Name) and no.func.id == "t":
                    onde = f"{arq.relative_to(RAIZ)}:{no.lineno}"
                    if len(no.args) < 2:
                        problemas.append(f"{onde}: falta o português")
                        continue
                    en, pt = no.args[:2]
                    if not all(isinstance(a, ast.Constant) and isinstance(a.value, str) for a in (en, pt)):
                        problemas.append(f"{onde}: os textos precisam ser literais")
                        continue
                    if not en.value.strip() or not pt.value.strip():
                        problemas.append(f"{onde}: texto vazio")
                    campos = lambda s: set(re.findall(r"{(\w*)}", s))  # noqa: E731
                    if campos(en.value) != campos(pt.value):
                        problemas.append(f"{onde}: campos diferentes {campos(en.value)} x {campos(pt.value)}")
        self.assertEqual(problemas, [])


class RegrasDeCasa(unittest.TestCase):
    def test_sem_shell(self):
        problemas = []
        for arq in ARQUIVOS:
            texto = arq.read_text(encoding="utf-8")
            for proibido in ("shell=True", "os.system(", "os.popen(", "cmd /c", "cmd.exe"):
                if proibido in texto:
                    problemas.append(f"{arq.name}: {proibido}")
            for no in ast.walk(arvore(arq)):
                if (isinstance(no, ast.Call) and isinstance(no.func, ast.Attribute) and no.func.attr in CHAMADAS_DE_PROCESSO
                        and no.args and isinstance(no.args[0], (ast.Constant, ast.JoinedStr, ast.BinOp))):
                    problemas.append(f"{arq.name}:{no.lineno}: comando montado como texto")
        self.assertEqual(problemas, [])

    def test_so_biblioteca_padrao(self):
        padrao = set(sys.stdlib_module_names) | {"tela", "__future__"}
        fora = []
        for arq in ARQUIVOS:
            for no in ast.walk(arvore(arq)):
                if isinstance(no, ast.Import):
                    nomes = [a.name for a in no.names]
                elif isinstance(no, ast.ImportFrom) and no.level == 0:
                    nomes = [no.module or ""]
                else:
                    continue
                fora += [f"{arq.name}: {n}" for n in nomes if n.split(".")[0] not in padrao]
        self.assertEqual(fora, [])

    def test_nao_toca_em_processos_de_jogos(self):
        proibidas = ("OpenProcess", "ReadProcessMemory", "WriteProcessMemory", "VirtualAllocEx", "SetWindowsHookEx",
                     "CreateRemoteThread", "LVM_SETITEMPOSITION")
        achou = [f"{a.name}: {p}" for a in ARQUIVOS for p in proibidas if p in a.read_text(encoding="utf-8")]
        self.assertEqual(achou, [])


class ImportacaoSemWindows(unittest.TestCase):
    def test_importa_tudo_sem_carregar_dll(self):
        """Com ctypes.WinDLL/windll substituídos por falsos que falham, todos os módulos ainda importam:
        nenhuma DLL do Windows é carregada na importação."""
        codigo = textwrap.dedent(f"""
            import ctypes, sys, importlib
            def falso(*a, **k):
                raise AssertionError("DLL carregada na importação")
            ctypes.WinDLL = falso
            class SemDll:
                def __getattr__(self, n):
                    raise AssertionError("ctypes.windll usado na importação")
            ctypes.windll = SemDll()
            sys.path.insert(0, {str(RAIZ)!r})
            mods = ["tela", "tela.win", "tela.idioma", "tela.dados", "tela.icones", "tela.shell_com", "tela.telas",
                    "tela.vigia", "tela.bandeja", "tela.atualizador", "tela.sistema", "tela.icone"]
            try:
                import tkinter
                mods += ["tela.tema", "tela.app", "tela.paginas.inicio", "tela.paginas.icones", "tela.paginas.monitores",
                         "tela.paginas.dicas", "tela.paginas.apoio", "tela.paginas.config"]
            except ImportError:
                pass
            for m in mods:
                importlib.import_module(m)
            print("ok", len(mods))
        """)
        r = subprocess.run([sys.executable, "-I", "-c", codigo], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("ok", r.stdout)


if __name__ == "__main__":
    unittest.main()
