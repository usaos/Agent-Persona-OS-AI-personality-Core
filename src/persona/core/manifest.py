import json
from pathlib import Path
from .models import PersonaManifest


class ManifestManager:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.manifest_path = self.root / "manifest.json"

    def read(self) -> PersonaManifest:
        if self.manifest_path.exists():
            data = json.loads(self.manifest_path.read_text(encoding="utf-8"))
            return PersonaManifest(**data)
        return PersonaManifest()

    def write(self, manifest: PersonaManifest):
        self.manifest_path.write_text(
            manifest.model_dump_json(indent=2),
            encoding="utf-8"
        )
