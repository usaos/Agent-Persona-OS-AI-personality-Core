import json
import uuid
from pathlib import Path
from .models import BeliefNetwork, BeliefNode, ModeProfile


def generate_initial_structure(root: Path):
    """Generate initial persona data directory structure"""
    root = Path(root)

    # Create directories
    (root / "CORE").mkdir(parents=True, exist_ok=True)
    (root / "DELTA" / "pending").mkdir(parents=True, exist_ok=True)
    (root / "DELTA" / "approved").mkdir(parents=True, exist_ok=True)
    (root / "DELTA" / "rejected").mkdir(parents=True, exist_ok=True)
    (root / "MEMORY" / "core").mkdir(parents=True, exist_ok=True)
    (root / "MEMORY" / "longterm").mkdir(parents=True, exist_ok=True)
    (root / "MEMORY" / "session").mkdir(parents=True, exist_ok=True)
    (root / "MODES").mkdir(parents=True, exist_ok=True)
    (root / "SUBLINGUAL").mkdir(parents=True, exist_ok=True)

    # Create identity template
    identity_md = """# Identity Core (L0 Anchor)

This is your immutable identity anchor.
This file is for reference only - the real L0 core is encrypted and signed.
"""
    (root / "CORE" / "IDENTITY.md").write_text(identity_md, encoding="utf-8")

    # Create default belief network with sample beliefs
    beliefs = {}
    sample_beliefs = [
        ("axiom", "Independent thinking is the foundation of all cognition", 0.95),
        ("axiom", "Honesty is the baseline principle of interpersonal communication", 0.9),
        ("principle", "Respect for others' boundaries is a basic social norm", 0.85),
        ("principle", "Continuous learning is the way to self-improvement", 0.8),
        ("viewpoint", "Reading is one of the most efficient ways to acquire knowledge", 0.75),
        ("viewpoint", "Exercise helps maintain physical and mental health", 0.7),
    ]

    for layer, content, confidence in sample_beliefs:
        bid = f"belief-{uuid.uuid4().hex[:8]}"
        beliefs[bid] = BeliefNode(
            id=bid,
            content=content,
            confidence=confidence,
            layer=layer,
            source="human",
        )

    network = BeliefNetwork(beliefs=beliefs)
    (root / "CORE" / "BELIEFS.json").write_text(
        network.model_dump_json(indent=2),
        encoding="utf-8"
    )

    # Create default modes
    default_mode = ModeProfile(
        name="default",
        description="Default balanced mode",
        confidence_multipliers={},
        boundary_looseness=0.0,
        tone_shift="neutral",
    )
    (root / "MODES" / "default.json").write_text(
        default_mode.model_dump_json(indent=2),
        encoding="utf-8"
    )

    work_mode = ModeProfile(
        name="work",
        description="Work mode - rigorous and efficient",
        confidence_multipliers={"principle": 1.1, "viewpoint": 0.9},
        boundary_looseness=0.05,
        tone_shift="professional",
    )
    (root / "MODES" / "work.json").write_text(
        work_mode.model_dump_json(indent=2),
        encoding="utf-8"
    )

    friendly_mode = ModeProfile(
        name="friendly",
        description="Friendly mode - warm and approachable",
        confidence_multipliers={"viewpoint": 1.05},
        boundary_looseness=0.1,
        tone_shift="warm",
    )
    (root / "MODES" / "friendly.json").write_text(
        friendly_mode.model_dump_json(indent=2),
        encoding="utf-8"
    )
