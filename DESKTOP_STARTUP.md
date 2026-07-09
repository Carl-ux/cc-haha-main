# Desktop Startup Notes

## Changed Surface

desktop

## What Happened This Time

The desktop app needs two pieces during development:

- Vite renderer on `http://localhost:1420`
- Electron main process, pointed at that renderer URL

In this session, Vite was already running on port `1420`, so the successful startup did not run the full `electron:dev` script again. Instead, Electron was rebuilt and then launched against the existing Vite renderer.

## Commands Actually Used

From the repository root:

```bash
cd /Users/fei/Documents/CC/cc-haha-main/desktop
bun run build:electron
```

Then Electron was launched with:

```bash
cd /Users/fei/Documents/CC/cc-haha-main/desktop
export ELECTRON_RENDERER_URL=http://localhost:1420
export NO_PROXY=localhost,127.0.0.1,::1
export no_proxy=localhost,127.0.0.1,::1
bunx electron ./electron-dist/main.cjs
```

To hand the running process to the local macOS Terminal, a temporary `.command` file was opened with:

```bash
open -a Terminal /Users/fei/Documents/CC/cc-haha-main/.tmp-start-desktop.command
```

That temporary file contained:

```bash
#!/bin/zsh
cd /Users/fei/Documents/CC/cc-haha-main/desktop || exit 1
export ELECTRON_RENDERER_URL=http://localhost:1420
export NO_PROXY=localhost,127.0.0.1,::1
export no_proxy=localhost,127.0.0.1,::1
exec bunx electron ./electron-dist/main.cjs
```

The temporary `.tmp-start-desktop.command` file was deleted after startup.

## Recommended Command For Next Time

If no desktop dev server is already running, use the project script:

```bash
cd /Users/fei/Documents/CC/cc-haha-main/desktop
bun run electron:dev
```

This script builds Electron, starts Vite on `http://localhost:1420`, waits for it, and then opens Electron.

## If Port 1420 Is Already Running

If `bun run electron:dev` fails because port `1420` is already occupied, reuse the existing Vite server and only start Electron:

```bash
cd /Users/fei/Documents/CC/cc-haha-main/desktop
bun run build:electron
ELECTRON_RENDERER_URL=http://localhost:1420 \
NO_PROXY=localhost,127.0.0.1,::1 \
no_proxy=localhost,127.0.0.1,::1 \
bunx electron ./electron-dist/main.cjs
```

## Useful Checks

Check whether Vite is listening on port `1420`:

```bash
lsof -nP -iTCP:1420 -sTCP:LISTEN
```

Check whether Electron is running:

```bash
pgrep -fl "electron ./electron-dist/main.cjs|Electron.app/Contents/MacOS/Electron ./electron-dist/main.cjs|vite"
```

## Notes

- The standalone server command `SERVER_PORT=3456 bun run src/server/index.ts` was tested, but it was not needed for the final desktop startup.
- Electron starts its own internal server runtime during desktop dev launch.
- Credential warnings for Telegram, Feishu, WeChat, DingTalk, or WhatsApp sidecars do not block the desktop UI from starting.
