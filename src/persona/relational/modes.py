import json
from pathlib import Path
from ..core.models import ModeProfile
from ..core.manifest import ManifestManager


class ModeManager:
    """Relational mode manager - weight shifts only, no personality split"""

    def __init__(self, root: Path):
        self.root = Path(root)
        self.modes_dir = self.root / "MODES"

    def list_modes(self) -> list:
        """List all available modes"""
        modes = []
        if self.modes_dir.exists():
            for f in sorted(self.modes_dir.glob("*.json")):
                try:
                    data = json.loads(f.read_text(encoding="utf-8"))
                    modes.append(ModeProfile(**data))
                except Exception:
                    pass
        return modes

    def get_mode(self, name: str) -> ModeProfile | None:
        """Get a specific mode by name"""
        mode_path = self.modes_dir / f"{name}.json"
        if mode_path.exists():
            try:
                data = json.loads(mode_path.read_text(encoding="utf-8"))
                return ModeProfile(**data)
            except Exception:
                return None
        return None

    def get_active_mode(self) -> str:
        """Get the name of the currently active mode"""
        manifest = ManifestManager(self.root).read()
        return manifest.active_mode

    def activate(self, mode_name: str) -> bool:
        """Activate a mode"""
        mode_path = self.modes_dir / f"{mode_name}.json"
        if not mode_path.exists():
            return False

        manifest = ManifestManager(self.root).read()
        manifest.active_mode = mode_name
        ManifestManager(self.root).write(manifest)
        return True

    def save_mode(self, mode: ModeProfile):
        """Save or update a mode profile"""
        self.modes_dir.mkdir(parents=True, exist_ok=True)
        mode_path = self.modes_dir / f"{mode.name}.json"
        mode_path.write_text(mode.model_dump_json(indent=2), encoding="utf-8")
