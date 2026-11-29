# Free Windows release candidate — 1 December 2026 target

1. Put the updated local work on a GitHub branch and run **Actions → Build and smoke-test Windows installer** on that branch (manual dispatch). GitHub must already know the workflow on the default branch for manual dispatch. No auto-publish is configured.
2. CI builds a windowed app from a public asset allowlist, then uses Inno Setup to create `Vanijen-AI-Setup-x64.exe`. It attempts install/launch/uninstall on the Windows runner before exposing installer and portable artifacts. These are candidates, not public releases.
3. On a clean Windows x64 user machine, install and launch via the **new Start menu shortcut**. Confirm guest/skip key setup, masked local key entry, real Sarvam reply, pause-to-send, mic off/on, both characters, widget hover/switch/expand, permission-based camera, and uninstall. Check coexistence with any old install/shortcut. Pro stays Coming soon. Check unsigned-installer/SmartScreen behavior before choosing to ship; no signing is configured.
4. Publish the tested installer and matching SHA-256 to a versioned public release, then link only that tested installer from the website. Portable is an optional complete folder archive, not a lone application EXE. Keep Download Free disabled if any gate is not met by the target date.

## Optional private Vaani motion

Settings → Open local Vaani clips folder. Copy private clips as `idle.mp4`, `listening.mp4`, `thinking.mp4`, and/or `mock_gussa.mp4`, then restart. Missing clips use the static portrait. The folder is outside the Windows installer location and clips are never packaged or uploaded.
