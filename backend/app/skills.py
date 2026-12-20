"""Built-in JARVIS skills. Only reviewed, in-repository skills are registered."""

SKILLS = {
    "memory_notes": {
        "id": "memory_notes",
        "name": "Hukommelse",
        "description": "Lagre notater i JARVIS sin lokale hukommelse.",
        "permissions": ["memory.read", "memory.write"],
        "task_types": ["save_memory_note"],
        "built_in": True,
    },
    "pc_status": {
        "id": "pc_status",
        "name": "PC-oversikt",
        "description": "Vis CPU, RAM, disk og tilgjengelig NVIDIA GPU-status.",
        "permissions": ["system.read"],
        "task_types": [],
        "built_in": True,
    },
    "app_launcher": {
        "id": "app_launcher",
        "name": "Appstarter",
        "description": "Åpne godkjente Windows-programmer og mappene Skrivebord, Dokumenter og Nedlastinger etter godkjenning.",
        "permissions": ["apps.launch"],
        "task_types": ["launch_app", "open_folder"],
        "built_in": True,
    },
    "workspace_files": {
        "id": "workspace_files",
        "name": "Tekstfiler",
        "description": "Liste og lese tekstfiler, og opprette nye etter godkjenning.",
        "permissions": ["workspace.read", "workspace.create"],
        "task_types": ["create_workspace_file"],
        "built_in": True,
    },
}


def get_skill(skill_id: str) -> dict | None:
    return SKILLS.get(skill_id)


def list_skill_definitions() -> list[dict]:
    return [dict(skill) for skill in SKILLS.values()]
