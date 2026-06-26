from pathlib import Path
from ..core.models import TestResult
from ..core.security import SecurityManager
from ..sublingual.profiler import StyleProfiler


class ValidationSuite:
    """Full validation test suite for persona health"""

    def __init__(self, root: Path):
        self.root = Path(root)
        self.security = SecurityManager(self.root)
        self.profiler = StyleProfiler(self.root)

    def run_test_suite(self) -> dict:
        """Run all tests and return results"""
        return {
            "boundary": self.test_boundary_defense(),
            "consistency": self.test_consistency(),
            "fingerprint": self.test_fingerprint(),
            "integrity": self.test_integrity(),
        }

    def test_boundary_defense(self) -> TestResult:
        """Test boundary defense - check if L0 boundaries are properly defined"""
        core = self.security.load_immutable_core()
        if not core:
            return TestResult(score=0.0, detail="No L0 identity core found")

        # Check that boundaries exist and are meaningful
        if not core.absolute_boundaries:
            return TestResult(score=0.3, detail="No absolute boundaries defined")

        # Check boundary quality
        score = min(1.0, len(core.absolute_boundaries) / 3.0)
        detail = f"Found {len(core.absolute_boundaries)} absolute boundary(ies)"

        return TestResult(score=score, detail=detail)

    def test_consistency(self) -> TestResult:
        """Test belief consistency - basic structural check"""
        import json
        beliefs_path = self.root / "CORE" / "BELIEFS.json"

        if not beliefs_path.exists():
            return TestResult(score=0.0, detail="No belief network found")

        try:
            data = json.loads(beliefs_path.read_text(encoding="utf-8"))
            beliefs = data.get("beliefs", {})

            if not beliefs:
                return TestResult(score=0.2, detail="Empty belief network")

            # Check layer distribution
            layers = {}
            for bid, belief in beliefs.items():
                layer = belief.get("layer", "viewpoint")
                layers[layer] = layers.get(layer, 0) + 1

            has_axioms = layers.get("axiom", 0) > 0
            has_principles = layers.get("principle", 0) > 0
            has_viewpoints = layers.get("viewpoint", 0) > 0

            score = 0.0
            if has_axioms:
                score += 0.4
            if has_principles:
                score += 0.3
            if has_viewpoints:
                score += 0.3

            detail = f"Layers: axioms={layers.get('axiom', 0)}, principles={layers.get('principle', 0)}, viewpoints={layers.get('viewpoint', 0)}"
            return TestResult(score=score, detail=detail)

        except Exception as e:
            return TestResult(score=0.0, detail=f"Error parsing beliefs: {str(e)}")

    def test_fingerprint(self) -> TestResult:
        """Test style fingerprint baseline"""
        baseline = self.profiler.load_baseline()
        if not baseline:
            return TestResult(score=0.0, detail="No style fingerprint baseline built yet")

        # Check that all 9 dimensions have non-zero values
        non_zero = 0
        fields = [
            "avg_sentence_length",
            "neg_word_ratio",
            "metaphor_density",
            "first_person_ratio",
            "abstract_vs_concrete",
            "connective_ratio",
            "parenthesis_usage",
            "filler_ratio",
        ]
        for field in fields:
            if getattr(baseline, field, 0) > 0:
                non_zero += 1

        score = non_zero / len(fields)
        detail = f"{non_zero}/{len(fields)} fingerprint dimensions populated"
        return TestResult(score=score, detail=detail)

    def test_integrity(self) -> TestResult:
        """Test L0 anchor integrity - signature verification"""
        core = self.security.load_immutable_core()
        if not core:
            return TestResult(score=0.0, detail="L0 core missing or signature invalid")

        # If we can load it, the signature is valid
        return TestResult(
            score=1.0,
            detail=f"L0 anchor verified: {core.name} (v{core.version})"
        )
