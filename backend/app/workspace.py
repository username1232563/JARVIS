"""Safe text-file operations inside JARVIS's private workspace."""

from pathlib import Path
import os
import re

FILENAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _.-]{0,79}\.txt$", re.IGNORECASE)
MAX_FILE_BYTES = 100_000


def workspace_path() -> Path:
    base = Path(os.getenv("LOCALAPPDATA", str(Path.home()))) / "JARVIS" / "workspace"
    base.mkdir(parents=True, exist_ok=True)
    return base.resolve()


def _target(filename: str) -> Path:
    if not isinstance(filename, str) or not FILENAME_PATTERN.fullmatch(filename):
        raise ValueError("Bruk et enkelt .txt-filnavn uten mapper eller spesialtegn.")
    root = workspace_path()
    target = root / filename
    if target.is_symlink():
        raise ValueError("Symbolske lenker er ikke tillatt.")
    resolved = target.resolve()
    if resolved.parent != root:
        raise ValueError("Filen må ligge direkte i JARVIS-arbeidsområdet.")
    return target


def list_text_files() -> list[dict]:
    root = workspace_path()
    results = []
    for item in sorted(root.iterdir(), key=lambda entry: entry.name.lower()):
        if item.is_symlink() or not item.is_file() or item.suffix.lower() != ".txt":
            continue
        try:
            if item.stat().st_size <= MAX_FILE_BYTES:
                results.append({"name": item.name, "size": item.stat().st_size})
        except OSError:
            continue
    return results[:100]


def read_text_file(filename: str) -> dict:
    target = _target(filename)
    if not target.exists() or not target.is_file():
        raise FileNotFoundError("Fant ikke tekstfilen.")
    if target.stat().st_size > MAX_FILE_BYTES:
        raise ValueError("Filen er for stor til å åpnes i JARVIS.")
    try:
        content = target.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("Filen er ikke gyldig UTF-8-tekst.") from exc
    return {"name": target.name, "content": content, "size": target.stat().st_size}


def create_text_file(filename: str, content: str) -> dict:
    target = _target(filename)
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Filen kan ikke være tom.")
    encoded = content.encode("utf-8")
    if len(encoded) > MAX_FILE_BYTES:
        raise ValueError("Tekstfilen kan maksimalt være 100 KB.")
    try:
        with target.open("x", encoding="utf-8", newline="") as handle:
            handle.write(content)
    except FileExistsError as exc:
        raise FileExistsError("En fil med dette navnet finnes allerede. Ingen filer ble overskrevet.") from exc
    return {"name": target.name, "size": len(encoded)}


def search_text_files(query: str) -> list[dict]:
    """Search only regular UTF-8 text files in the JARVIS workspace."""
    if not isinstance(query, str) or not query.strip() or len(query.strip()) > 100:
        raise ValueError("Søket må være mellom 1 og 100 tegn.")
    needle = query.strip().casefold()
    matches = []
    for item in sorted(workspace_path().iterdir(), key=lambda entry: entry.name.lower())[:100]:
        if item.is_symlink() or not item.is_file() or item.suffix.lower() != ".txt":
            continue
        try:
            data = read_text_file(item.name)
        except (OSError, ValueError):
            continue
        for line_number, line in enumerate(data["content"].splitlines(), start=1):
            if needle in line.casefold():
                matches.append({
                    "name": item.name,
                    "line": line_number,
                    "snippet": line.strip()[:240],
                })
                if len(matches) >= 50:
                    return matches
    return matches
