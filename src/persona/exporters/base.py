from pathlib import Path
from ..core.runtime import PersonalityRuntime


class BaseExporter:
    """Base class for all platform exporters"""

    def __init__(self, root: Path):
        self.root = Path(root)
        self.runtime = PersonalityRuntime(self.root)

    def get_system_prompt(self, mode_name: str = None) -> str:
        """Get the full system prompt for the persona"""
        return self.runtime.build_system_prompt(mode_name)

    def export(self, mode_name: str = None) -> str:
        """Export the persona in the platform-specific format.
        Must be implemented by subclasses.
        """
        raise NotImplementedError
