# Security policy

## Reporting a vulnerability

Please **don't open a public issue** for security problems. Use GitHub's private reporting instead:
**Security › Report a vulnerability** on this repository. Describe the problem, how to reproduce it and the impact.
You should get a reply within a few days.

## What the program never does

- **Never asks for administrator** rights and never elevates itself.
- **Never touches games**: it doesn't open, read or write other processes or their memory, doesn't inject code, doesn't
  install global keyboard/mouse hooks and draws no overlays. Anti-cheat systems have nothing to see.
- **Never writes into Explorer's memory**: icon positions are read and set through the documented Shell interfaces
  (`IShellWindows`, `IFolderView`, `IFolderView2`).
- **Never runs commands through a shell**: no `shell=True`, `os.system` or `cmd /c`; external tools (`git`, `powershell`
  for shortcuts) are called by full path with argument lists, and values for PowerShell go through environment variables.
- **Never sends anything**: no telemetry. The only network access is `git` to this repository, when you ask for it.

## What it changes in Windows (always reversible)

- **Icon positions** on the desktop — the previous arrangement is saved first (Undo).
- **“Auto arrange” / “Align to grid”** — only if you say Yes; Undo turns them back on.
- **Monitor refresh rate** — only after confirmation, tested first (`CDS_TEST`), and reverted by itself after 15 seconds
  unless you click Keep.
- **Shortcuts** — desktop and Startup folder, only when you ask.
