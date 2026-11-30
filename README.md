# 🗂 Tidy Screen

**Saves where your desktop icons are and puts everything back after gaming. Warns you when your monitor dropped back to 60 Hz.**

![Windows 10/11](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6) ![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB) ![MIT license](https://img.shields.io/badge/license-MIT-green) ![Free](https://img.shields.io/badge/price-free-brightgreen)

*[Leia em português](README.pt-BR.md)* · **[Install](#install)** · **[Support](#support)**

### Fixes problems like

- "My desktop icons move around by themselves after I play."
- "I played CS in stretched 4:3 and all my icons got scrambled."
- "Windows shuffled my icons after an update/restart."
- "My 144 Hz monitor went back to 60 Hz and I didn't even notice."
- "How do I save desktop icon positions in Windows 11?"

### What it does

- 📌 **Save icon positions** — one click saves where every icon is, together with the resolution and the monitor layout. Up to 10 arrangements are kept (⭐ favorites never leave).
- ↩ **Put the icons back** — one click restores everything. It first saves the current mess so you can **undo**. Deleted icons are skipped; new icons stay where they are.
- 🎮 **By itself after gaming** (optional) — when a full-screen game changes the resolution and it goes back to normal, it waits 3 seconds and restores your icons, with a "Click here to undo" notice.
- 🖥 **Monitor at its maximum Hz** — shows the current and maximum Hz of each monitor, switches with one click (with Windows' own 15-second test: if the picture doesn't come back, it reverts) and warns when a monitor drops below its maximum.
- 💡 **Why does this happen?** — plain explanations and shortcuts to the right Windows settings.
- Lives in the tray (near the clock), optionally starts with Windows, in English and Brazilian Portuguese.

> Windows 10/11 · Python 3.10+ (standard library only) · MIT license · No data collection

## Install

**Easy way:** download [`Instalar-Tela-Arrumada.cmd`](Instalar-Tela-Arrumada.cmd) and double-click it. It:

1. checks Python and Git (and offers to install them with `winget` if missing);
2. downloads the program to `%LOCALAPPDATA%\Programs\TelaArrumada`;
3. creates the shortcuts (desktop + start with Windows) and opens the program.

**Manual:**

```powershell
git clone https://github.com/Folgado/tela-arrumada.git
cd tela-arrumada
powershell -ExecutionPolicy Bypass -File .\instalar.ps1
```

Or just run it, without shortcuts: `pythonw tela_arrumada.pyw`.

### Update

Click **⟳ Update program** (bottom left). It runs `git pull` and restarts. If you turn on "Check for a new version on startup" in Settings, a yellow bar shows up when there is a new version.

## Use

| Page | What you can do |
|---|---|
| 🏠 Home | Last saved arrangement, Save / Put back / Undo buttons, each monitor's Hz and the "Put the icons back by myself" switch. |
| 📌 Icons | Saved arrangements (name, date, resolution, number of icons): put back, ⭐ favorite, rename, delete, undo. |
| 🖥 Monitors | Current × maximum Hz at the current resolution, "Use N Hz" button with automatic revert, warning when it drops. |
| 💡 Why does this happen? | Auto arrange, different scaling between monitors, exclusive full-screen games — and how to avoid them. |
| ⚙ Settings | Language, start with Windows, close to tray, automatic restore, Hz warning, updates, data folder. |
| 💜 Support the project | Pix key and other ways to help. |

## FAQ

**Does it work with 2 monitors (or a TV)?** Yes. Each arrangement stores the monitor layout. If it's different when restoring (TV turned off, for example), the program warns you and asks whether to restore anyway. The automatic restore only happens with the same layout.

**Does it need administrator rights?** No. Nothing in the program asks for administrator.

**Does it touch games or anti-cheat?** No. It never opens, reads or touches game processes, memory or files, and uses no hooks or overlays. It only talks to the Windows desktop (through the official Shell interface) and to the Windows display APIs. It just notices that the resolution changed, like any Windows window does.

**What if I delete an icon?** It's skipped when restoring (listed as "not found"). New icons that weren't in the arrangement stay where they are.

**What about OneDrive on the desktop?** It works. Icons are recognized by their file name inside the desktop, so moving the desktop folder to OneDrive doesn't break it.

## Privacy

- Nothing is sent to the internet. The only connection is `git` to this repository when you ask to update (or turn on update checks).
- Data lives in `%LOCALAPPDATA%\TelaArrumada` as readable JSON: settings and arrangements (icon names and positions). See [PRIVACY.md](PRIVACY.md).

## Security

- Never asks for administrator, never runs commands through a shell and calls Windows tools by full path.
- Every change can be reverted: restoring saves the previous arrangement (Undo) and switching Hz reverts by itself unless you confirm.
- Found a vulnerability? See [SECURITY.md](SECURITY.md).

## Support

Tidy Screen is free. If it makes your day easier, consider supporting it:

- 💠 **Pix** (Brazil, random key): `8fdf6d27-f792-4caf-8461-f8955889804c` — also shown on the **💜 Support the project** page inside the program.
- ⭐ Star the repository: it helps other people find the program.
- 📣 Tell friends who game.

From the same author: [🎛 Device Hub](https://github.com/Folgado/central-de-dispositivos) — controllers, sound and monitors for Windows in one place.

## License

[MIT](LICENSE).
