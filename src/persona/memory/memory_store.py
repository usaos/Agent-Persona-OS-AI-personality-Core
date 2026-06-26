import json
import uuid
from pathlib import Path
from datetime import datetime
from ..core.models import MemoryItem


class MemoryStore:
    """Three-level memory system with decay"""

    def __init__(self, root: Path):
        self.root = Path(root)
        self.memory_dir = self.root / "MEMORY"

    def initialize(self):
        """Initialize memory directories"""
        for level in ["core", "longterm", "session"]:
            (self.memory_dir / level).mkdir(parents=True, exist_ok=True)

    def _get_level_dir(self, level: str) -> Path:
        return self.memory_dir / level

    def _calculate_self_relevance(self, content: str) -> float:
        """Calculate self-relevance score based on first-person pronouns"""
        first_person_words = ["I", "me", "my", "mine", "myself", "我", "我的"]
        words = content.lower().split()
        if not words:
            return 0.3
        fp_count = sum(1 for w in words if w.strip(".,!?") in first_person_words)
        return min(1.0, 0.3 + (fp_count / len(words)) * 0.7)

    def add_memory(self, content: str, level: str = "longterm") -> MemoryItem:
        """Add a new memory item"""
        item = MemoryItem(
            id=f"mem-{uuid.uuid4().hex[:12]}",
            content=content,
            level=level,
            self_relevance_score=self._calculate_self_relevance(content),
        )

        level_dir = self._get_level_dir(level)
        level_dir.mkdir(parents=True, exist_ok=True)

        filepath = level_dir / f"{item.id}.json"
        filepath.write_text(item.model_dump_json(indent=2), encoding="utf-8")

        return item

    def get_recent_memories(self, limit: int = 20) -> list:
        """Get most recent memories across all levels"""
        all_memories = []

        for level in ["core", "longterm", "session"]:
            level_dir = self._get_level_dir(level)
            if level_dir.exists():
                for f in level_dir.glob("*.json"):
                    try:
                        data = json.loads(f.read_text(encoding="utf-8"))
                        all_memories.append(MemoryItem(**data))
                    except Exception:
                        pass

        # Sort by timestamp descending
        all_memories.sort(key=lambda m: m.timestamp, reverse=True)
        return all_memories[:limit]

    def search_memories(self, query: str, limit: int = 10) -> list:
        """Simple keyword search in memories"""
        results = []
        query_lower = query.lower()

        for level in ["core", "longterm", "session"]:
            level_dir = self._get_level_dir(level)
            if level_dir.exists():
                for f in level_dir.glob("*.json"):
                    try:
                        data = json.loads(f.read_text(encoding="utf-8"))
                        item = MemoryItem(**data)
                        if query_lower in item.content.lower():
                            results.append(item)
                    except Exception:
                        pass

        # Sort by relevance (self_relevance * decay)
        results.sort(
            key=lambda m: m.self_relevance_score * m.decay_factor,
            reverse=True
        )
        return results[:limit]

    def delete_memory(self, memory_id: str) -> bool:
        """Delete a memory item by ID"""
        for level in ["core", "longterm", "session"]:
            filepath = self._get_level_dir(level) / f"{memory_id}.json"
            if filepath.exists():
                filepath.unlink()
                return True
        return False
