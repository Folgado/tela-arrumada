# Contributing

Thanks for wanting to help! Every contribution is welcome: bug fixes, translations, clearer texts.

## House rules

1. **Python standard library only** (tkinter, ctypes, json…). No `pip install` — the program must run on any PC with Python.
2. **Privacy**: no telemetry and no data leaving the PC. The only network use is `git` to this repository when the user asks for (or turns on) updates. Anything saved goes to `%LOCALAPPDATA%\TelaArrumada` as readable JSON, written atomically (temporary file + `os.replace`).
3. **Always reversible, with a visible Undo**: restoring icons saves the previous arrangement first; switching Hz keeps the previous mode and reverts by itself after 15 s unless confirmed.
4. **Easy to use**: short, plain texts. When a technical term is needed, explain it in half a sentence. Actions that change the system ask for confirmation (except the automatic restore, which the user turned on and which always offers Undo).
5. **Never elevate.** Nothing in v1 needs administrator.
6. **No shell**: never `shell=True`, `os.system` or `cmd /c`, never build commands from strings. Windows tools are called with an argument list and their full path.
7. **Never touch games**: no reading or writing other processes' memory, no injection, no global keyboard hooks, no overlays. The program only talks to the Explorer desktop (documented Shell COM interfaces) and the Windows display APIs.

`testes/test_codigo.py` checks several of these rules automatically.

## Texts and translations

Every user-facing text goes through `t()` from `tela/idioma.py`, with English first and Portuguese second:

```python
t("Saved: {n} icon(s).", "Guardado: {n} ícone(s).", n=len(itens))
```

Both texts must be literal, non-empty and use the same `{fields}` (a test checks it). To add a language, create
`tela/idiomas/<code>.json` with `"_name"` (shown in Settings) and one entry per English text. Missing entries fall back to English.

## Tests

```powershell
python -m unittest
```

They run on any system (Windows, Linux, macOS): the icon logic (`tela/icones.py`), the automatic-restore state machine
(`tela/vigia.py`, class `Regras`) and the Hz math (`tela/telas.py`) are pure code, and every module imports without loading
Windows DLLs.

## Running for development

```powershell
python tela_arrumada.pyw --ignorar-instancia
```

To test without touching your real arrangements, use a separate data folder:

```powershell
$env:LOCALAPPDATA = "$env:TEMP\ta-test"; python tela_arrumada.pyw --ignorar-instancia
```

## Style

- Identifiers are in Portuguese, like the rest of the code (`arranjo` = arrangement, `icones` = icons, `telas` = screens, `vigia` = watcher).
- Visual components live in `tela/tema.py` (same look as Device Hub). Reuse them instead of new styles.
- One page per file in `tela/paginas/`, receiving `(pai, app)`, with an optional `atualizar_estado()`.

## Sending

1. Open an *issue* describing the problem or idea (mention your Windows version and monitors, if relevant).
2. Fork, create a branch and open a *pull request* describing what changed and how you tested it.
