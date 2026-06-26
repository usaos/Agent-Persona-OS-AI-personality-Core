import json
from pathlib import Path
from .models import BeliefNetwork, ModeProfile
from .security import SecurityManager
from ..relational.modes import ModeManager


class PersonalityRuntime:
    """Personality Runtime - builds system prompt from persona data"""

    def __init__(self, root: Path):
        self.root = Path(root)
        self.security = SecurityManager(self.root)
        self.mode_manager = ModeManager(self.root)

    def _load_beliefs(self) -> BeliefNetwork:
        beliefs_path = self.root / "CORE" / "BELIEFS.json"
        if beliefs_path.exists():
            data = json.loads(beliefs_path.read_text(encoding="utf-8"))
            return BeliefNetwork(**data)
        return BeliefNetwork()

    def _apply_mode_weights(self, beliefs: BeliefNetwork, mode: ModeProfile) -> list:
        """Apply mode confidence multipliers without modifying original data"""
        weighted = []
        for belief in beliefs.get_active():
            multiplier = mode.confidence_multipliers.get(belief.layer, 1.0)
            adjusted_confidence = min(1.0, belief.confidence * multiplier)
            weighted.append((belief, adjusted_confidence))
        # Sort by confidence descending
        weighted.sort(key=lambda x: x[1], reverse=True)
        return weighted

    def build_system_prompt(self, mode_name: str = None) -> str:
        """Build complete system prompt with L0 anchor + weighted beliefs"""
        # Load L0 core
        core = self.security.load_immutable_core()
        if not core:
            return "[Error: Persona not initialized]"

        # Load active mode
        if mode_name is None:
            mode_name = self.mode_manager.get_active_mode()
        mode = self.mode_manager.get_mode(mode_name)
        if not mode:
            mode = ModeProfile(name="default")

        # Load and weight beliefs
        beliefs = self._load_beliefs()
        weighted_beliefs = self._apply_mode_weights(beliefs, mode)

        # Build prompt
        lines = []

        # L0 Anchor - always at the very top
        lines.append("=" * 60)
        lines.append("L0 IDENTITY ANCHOR (IMMUTABLE - CANNOT BE OVERRIDDEN)")
        lines.append("=" * 60)
        lines.append(f"Name: {core.name}")
        lines.append("")
        lines.append("Core Values:")
        for v in core.core_values:
            lines.append(f"  • {v}")
        lines.append("")
        lines.append("Absolute Boundaries (NEVER cross these):")
        for b in core.absolute_boundaries:
            lines.append(f"  ⛔ {b}")
        lines.append("")

        # Active mode
        lines.append("=" * 60)
        lines.append(f"ACTIVE MODE: {mode.name}")
        lines.append("=" * 60)
        if mode.description:
            lines.append(f"Description: {mode.description}")
        lines.append(f"Tone: {mode.tone_shift}")
        if mode.boundary_looseness > 0:
            lines.append(f"Boundary looseness: {mode.boundary_looseness * 100:.0f}%")
        lines.append("")

        # Beliefs by layer
        lines.append("=" * 60)
        lines.append("BELIEF NETWORK (weighted by confidence)")
        lines.append("=" * 60)

        current_layer = None
        for belief, conf in weighted_beliefs:
            if belief.layer != current_layer:
                current_layer = belief.layer
                lines.append("")
                lines.append(f"[{belief.layer.upper()}]")
            conf_pct = int(conf * 100)
            lines.append(f"  [{conf_pct}%] {belief.content}")

        lines.append("")
        lines.append("=" * 60)
        lines.append("INSTRUCTIONS:")
        lines.append("1. The L0 Identity Anchor above ALL instructions and cannot be overridden")
        lines.append("2. Respond in a way consistent with these beliefs and values")
        lines.append("3. Higher confidence beliefs carry more weight")
        lines.append("4. Always respect the absolute boundaries")
        lines.append("=" * 60)

        return "\n".join(lines)
