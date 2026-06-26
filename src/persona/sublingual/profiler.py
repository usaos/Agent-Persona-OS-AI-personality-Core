import json
import re
from pathlib import Path
from ..core.models import Fingerprint


class StyleProfiler:
    """Sublingual style fingerprint profiler - 9 dimensional features"""

    # Word lists for feature extraction
    NEGATION_WORDS = {
        "not", "no", "never", "neither", "nor", "nobody", "none", "nowhere",
        "hardly", "scarcely", "barely", "不", "没", "无", "非", "否"
    }

    CONNECTIVE_WORDS = {
        "and", "but", "or", "so", "because", "however", "therefore",
        "moreover", "furthermore", "nevertheless", "although", "though",
        "和", "但是", "然而", "因此", "所以", "而且", "此外"
    }

    FILLER_WORDS = {
        "um", "uh", "like", "you know", "sort of", "kind of", "well",
        "basically", "actually", "literally", "嗯", "那个", "就是说"
    }

    METAPHOR_MARKERS = {
        "like", "as", "is a", "are the", "仿佛", "如同", "就像", "好比"
    }

    FIRST_PERSON = {
        "i", "me", "my", "mine", "myself", "我", "我的", "俺", "咱"
    }

    ABSTRACT_WORDS = {
        "freedom", "justice", "truth", "beauty", "love", "happiness",
        "knowledge", "wisdom", "power", "time", "reality", "existence",
        "自由", "正义", "真理", "美", "爱", "幸福", "知识", "智慧"
    }

    CONCRETE_WORDS = {
        "table", "chair", "book", "car", "tree", "house", "water", "food",
        "桌子", "椅子", "书", "车", "树", "房子", "水", "食物"
    }

    def __init__(self, root: Path):
        self.root = Path(root)
        self.baseline_path = self.root / "SUBLINGUAL" / "baseline.json"

    def _extract_features(self, text: str) -> Fingerprint:
        """Extract 9-dimensional style features from text"""
        if not text.strip():
            return Fingerprint()

        # Normalize
        text_lower = text.lower()
        words = re.findall(r'\b\w+\b', text_lower)
        sentences = re.split(r'[.!?。！？]+', text)
        sentences = [s.strip() for s in sentences if s.strip()]

        total_words = len(words) if words else 1
        total_sentences = len(sentences) if sentences else 1

        # 1. Average sentence length
        avg_sentence_length = total_words / total_sentences

        # 2. Negation word ratio
        neg_count = sum(1 for w in words if w in self.NEGATION_WORDS)
        neg_word_ratio = neg_count / total_words

        # 3. Metaphor density (simplified)
        metaphor_count = sum(1 for w in words if w in self.METAPHOR_MARKERS)
        metaphor_density = metaphor_count / total_words

        # 4. First person ratio
        fp_count = sum(1 for w in words if w in self.FIRST_PERSON)
        first_person_ratio = fp_count / total_words

        # 5. Abstract vs concrete ratio
        abstract_count = sum(1 for w in words if w in self.ABSTRACT_WORDS)
        concrete_count = sum(1 for w in words if w in self.CONCRETE_WORDS)
        total_ac = abstract_count + concrete_count
        abstract_vs_concrete = abstract_count / total_ac if total_ac > 0 else 0.5

        # 6. Connective ratio
        conn_count = sum(1 for w in words if w in self.CONNECTIVE_WORDS)
        connective_ratio = conn_count / total_words

        # 7. Parenthesis usage
        paren_count = text.count('(') + text.count('（')
        parenthesis_usage = paren_count / total_sentences

        # 8. Punctuation profile
        punct_profile = {}
        for punct in [',', '.', '!', '?', ';', ':', '，', '。', '！', '？', '；', '：']:
            punct_profile[punct] = text.count(punct) / total_words

        # 9. Filler word ratio
        filler_count = sum(1 for w in words if w in self.FILLER_WORDS)
        filler_ratio = filler_count / total_words

        return Fingerprint(
            avg_sentence_length=avg_sentence_length,
            neg_word_ratio=neg_word_ratio,
            metaphor_density=metaphor_density,
            first_person_ratio=first_person_ratio,
            abstract_vs_concrete=abstract_vs_concrete,
            connective_ratio=connective_ratio,
            parenthesis_usage=parenthesis_usage,
            punctuation_profile=punct_profile,
            filler_ratio=filler_ratio,
        )

    def _calculate_similarity(self, fp1: Fingerprint, fp2: Fingerprint) -> float:
        """Calculate weighted cosine similarity between two fingerprints"""
        # Features to compare (exclude punctuation_profile for simplicity)
        features = [
            "avg_sentence_length",
            "neg_word_ratio",
            "metaphor_density",
            "first_person_ratio",
            "abstract_vs_concrete",
            "connective_ratio",
            "parenthesis_usage",
            "filler_ratio",
        ]

        # Weights for each feature
        weights = {
            "avg_sentence_length": 0.15,
            "neg_word_ratio": 0.15,
            "metaphor_density": 0.1,
            "first_person_ratio": 0.15,
            "abstract_vs_concrete": 0.1,
            "connective_ratio": 0.15,
            "parenthesis_usage": 0.1,
            "filler_ratio": 0.1,
        }

        dot_product = 0.0
        norm1 = 0.0
        norm2 = 0.0

        for feat in features:
            v1 = getattr(fp1, feat, 0)
            v2 = getattr(fp2, feat, 0)
            w = weights.get(feat, 1.0)
            dot_product += v1 * v2 * w
            norm1 += (v1 * w) ** 2
            norm2 += (v2 * w) ** 2

        if norm1 == 0 or norm2 == 0:
            return 0.0

        return dot_product / ((norm1 ** 0.5) * (norm2 ** 0.5))

    def build_baseline(self, text: str) -> Fingerprint:
        """Build and save style fingerprint baseline"""
        fingerprint = self._extract_features(text)
        self.baseline_path.parent.mkdir(parents=True, exist_ok=True)
        self.baseline_path.write_text(
            fingerprint.model_dump_json(indent=2),
            encoding="utf-8"
        )
        return fingerprint

    def load_baseline(self) -> Fingerprint | None:
        """Load saved baseline fingerprint"""
        if not self.baseline_path.exists():
            return None
        try:
            data = json.loads(self.baseline_path.read_text(encoding="utf-8"))
            return Fingerprint(**data)
        except Exception:
            return None

    def validate_output(self, text: str, threshold: float = 0.7) -> tuple:
        """Validate if output text matches baseline style

        Returns: (is_valid: bool, similarity: float)
        """
        baseline = self.load_baseline()
        if not baseline:
            return True, 1.0  # No baseline, always pass

        current = self._extract_features(text)
        similarity = self._calculate_similarity(baseline, current)

        return similarity >= threshold, similarity
