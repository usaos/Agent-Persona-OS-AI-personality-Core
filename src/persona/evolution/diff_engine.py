import json
import uuid
from pathlib import Path
from datetime import datetime
from ..core.models import DeltaPatch, DeltaOperation, DeltaStatus, BeliefNetwork, BeliefNode
from ..core.manifest import ManifestManager


class DiffEngine:
    """Evolutionary Diff Engine - scans text and generates belief change proposals"""

    def __init__(self, root: Path):
        self.root = Path(root)
        self.pending_dir = self.root / "DELTA" / "pending"
        self.approved_dir = self.root / "DELTA" / "approved"
        self.rejected_dir = self.root / "DELTA" / "rejected"
        self.beliefs_path = self.root / "CORE" / "BELIEFS.json"

    def list_pending(self) -> list:
        """List all pending delta patches"""
        patches = []
        if self.pending_dir.exists():
            for f in sorted(self.pending_dir.glob("*.json")):
                try:
                    data = json.loads(f.read_text(encoding="utf-8"))
                    patches.append(DeltaPatch(**data))
                except Exception:
                    pass
        return patches

    def scan_and_diff(self, source_dir: str = "./notes") -> DeltaPatch | None:
        """Scan text files and generate evolution proposals"""
        source_path = Path(source_dir)
        if not source_path.exists():
            return None

        text_files = list(source_path.glob("*.txt")) + list(source_path.glob("*.md"))
        if not text_files:
            return None

        # Simple heuristic: extract potential new viewpoints
        new_beliefs = []
        for f in text_files:
            try:
                content = f.read_text(encoding="utf-8")
                # Simple extraction: look for first-person statements
                lines = content.split("\n")
                for line in lines:
                    line = line.strip()
                    if line.startswith(("I think", "I believe", "I feel", "In my opinion", "我认为", "我觉得")):
                        if len(line) > 10 and len(line) < 200:
                            new_beliefs.append(line)
            except Exception:
                pass

        if not new_beliefs:
            return None

        # Create a delta patch for the first new belief
        delta_id = f"delta-{uuid.uuid4().hex[:12]}"
        patch = DeltaPatch(
            id=delta_id,
            operation=DeltaOperation.ADD,
            payload={
                "content": new_beliefs[0],
                "layer": "viewpoint",
                "confidence": 0.6,
            },
            reason=f"Auto-extracted from {text_files[0].name}",
            source_evidence=[str(f.name) for f in text_files[:3]],
        )

        # Save to pending
        self.pending_dir.mkdir(parents=True, exist_ok=True)
        (self.pending_dir / f"{delta_id}.json").write_text(
            patch.model_dump_json(indent=2),
            encoding="utf-8"
        )

        return patch

    def _load_beliefs(self) -> BeliefNetwork:
        if self.beliefs_path.exists():
            data = json.loads(self.beliefs_path.read_text(encoding="utf-8"))
            return BeliefNetwork(**data)
        return BeliefNetwork()

    def _save_beliefs(self, network: BeliefNetwork):
        self.beliefs_path.write_text(
            network.model_dump_json(indent=2),
            encoding="utf-8"
        )

    def approve_delta(self, delta_id: str) -> bool:
        """Approve a pending delta and apply it to belief network"""
        patch_path = self.pending_dir / f"{delta_id}.json"
        if not patch_path.exists():
            return False

        try:
            data = json.loads(patch_path.read_text(encoding="utf-8"))
            patch = DeltaPatch(**data)
        except Exception:
            return False

        # Load beliefs
        beliefs = self._load_beliefs()

        # Apply patch
        if patch.operation == DeltaOperation.ADD:
            new_id = f"belief-{uuid.uuid4().hex[:8]}"
            new_belief = BeliefNode(
                id=new_id,
                content=patch.payload.get("content", ""),
                confidence=patch.payload.get("confidence", 0.75),
                layer=patch.payload.get("layer", "viewpoint"),
                source="evolution",
            )
            beliefs.beliefs[new_id] = new_belief

        elif patch.operation == DeltaOperation.MODIFY_CONFIDENCE:
            target_id = patch.target_belief_id
            if target_id in beliefs.beliefs:
                beliefs.beliefs[target_id].confidence = patch.payload.get("confidence", 0.75)
                beliefs.beliefs[target_id].updated_at = datetime.now()

        elif patch.operation == DeltaOperation.UPDATE_CONTENT:
            target_id = patch.target_belief_id
            if target_id in beliefs.beliefs:
                beliefs.beliefs[target_id].content = patch.payload.get("content", "")
                beliefs.beliefs[target_id].updated_at = datetime.now()

        elif patch.operation == DeltaOperation.DEPRECATE:
            target_id = patch.target_belief_id
            if target_id in beliefs.beliefs:
                beliefs.beliefs[target_id].is_active = False
                beliefs.beliefs[target_id].updated_at = datetime.now()

        # Save updated beliefs
        self._save_beliefs(beliefs)

        # Move patch to approved
        patch.status = DeltaStatus.APPROVED
        self.approved_dir.mkdir(parents=True, exist_ok=True)
        (self.approved_dir / f"{delta_id}.json").write_text(
            patch.model_dump_json(indent=2),
            encoding="utf-8"
        )
        patch_path.unlink()

        # Update manifest
        manifest = ManifestManager(self.root).read()
        manifest.evolution_count += 1
        manifest.last_merged_delta = delta_id
        ManifestManager(self.root).write(manifest)

        return True

    def reject_delta(self, delta_id: str, reason: str = "") -> bool:
        """Reject a pending delta"""
        patch_path = self.pending_dir / f"{delta_id}.json"
        if not patch_path.exists():
            return False

        try:
            data = json.loads(patch_path.read_text(encoding="utf-8"))
            patch = DeltaPatch(**data)
        except Exception:
            return False

        patch.status = DeltaStatus.REJECTED
        if reason:
            patch.reason = f"{patch.reason} | Rejected: {reason}"

        # Move to rejected
        self.rejected_dir.mkdir(parents=True, exist_ok=True)
        (self.rejected_dir / f"{delta_id}.json").write_text(
            patch.model_dump_json(indent=2),
            encoding="utf-8"
        )
        patch_path.unlink()

        return True
