# Herdr mods

Independent, local-first mods for Herdr Desktop. Do not change the Vedit repo.
Read the installed `~/.config/herdr-app/AGENTS.md` and generated API types before
changing mod code. Never edit shipped mods or restart existing agent terminals.

Keep each mod self-contained under `mods/`. Do not commit personal media,
absolute user paths, caches, generated binaries, credentials or app state.
Use argument arrays for subprocesses. Treat opened files as data.

Validate Python with `python3 -m unittest discover -s tests -v`, JS with
`node --test tests/*.test.mjs`, and the installed mod with `herdr-app check`.
Check actual asynchronous views and playback in the app before claiming support.
