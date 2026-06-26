import os
import sys
import tempfile
import shutil
from pathlib import Path

import pytest

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))


class TestSecurity:
    """Test security module"""

    def setup_method(self):
        self.tmpdir = Path(tempfile.mkdtemp())
        from persona.core.security import SecurityManager
        self.security = SecurityManager(self.tmpdir)

    def teardown_method(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_generate_keys(self):
        """Test key generation"""
        self.security.generate_all_keys()
        assert (self.tmpdir / ".security" / "rsa_private.pem").exists()
        assert (self.tmpdir / ".security" / "rsa_public.pem").exists()
        assert (self.tmpdir / ".security" / "fernet.key").exists()

    def test_save_and_load_identity(self):
        """Test saving and loading encrypted identity"""
        from persona.core.models import IdentityCore

        self.security.generate_all_keys()

        core = IdentityCore(
            name="Test User",
            core_values=["Honesty", "Curiosity"],
            absolute_boundaries=["Never lie"],
        )

        self.security.save_immutable_core(core)
        loaded = self.security.load_immutable_core()

        assert loaded is not None
        assert loaded.name == "Test User"
        assert len(loaded.core_values) == 2
        assert loaded.core_values[0] == "Honesty"
        assert len(loaded.absolute_boundaries) == 1

    def test_tamper_detection(self):
        """Test that tampering with encrypted file is detected"""
        from persona.core.models import IdentityCore

        self.security.generate_all_keys()

        core = IdentityCore(
            name="Test User",
            core_values=["Honesty"],
            absolute_boundaries=["Never lie"],
        )
        self.security.save_immutable_core(core)

        # Tamper with the file
        enc_file = self.tmpdir / "CORE" / "IMMUTABLE.json.enc"
        content = enc_file.read_bytes()
        # Flip some bytes in the middle
        tampered = bytearray(content)
        if len(tampered) > 50:
            tampered[50] = (tampered[50] + 1) % 256
        enc_file.write_bytes(bytes(tampered))

        # Should fail to load
        loaded = self.security.load_immutable_core()
        assert loaded is None


class TestMemory:
    """Test memory module"""

    def setup_method(self):
        self.tmpdir = Path(tempfile.mkdtemp())
        from persona.memory.memory_store import MemoryStore
        self.store = MemoryStore(self.tmpdir)
        self.store.initialize()

    def teardown_method(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_add_memory(self):
        """Test adding a memory"""
        item = self.store.add_memory("This is a test memory", level="longterm")
        assert item.id.startswith("mem-")
        assert item.content == "This is a test memory"
        assert item.level == "longterm"

    def test_get_recent(self):
        """Test getting recent memories"""
        for i in range(5):
            self.store.add_memory(f"Memory {i}", level="longterm")

        memories = self.store.get_recent_memories(limit=3)
        assert len(memories) == 3
        # Most recent first
        assert memories[0].content == "Memory 4"

    def test_search(self):
        """Test searching memories"""
        self.store.add_memory("I love programming in Python", level="longterm")
        self.store.add_memory("Today I went to the park", level="longterm")
        self.store.add_memory("Python is great for data science", level="longterm")

        results = self.store.search_memories("Python")
        assert len(results) >= 2

    def test_delete(self):
        """Test deleting a memory"""
        item = self.store.add_memory("To be deleted", level="session")
        assert self.store.delete_memory(item.id)
        assert not self.store.delete_memory(item.id)  # Already deleted


class TestModes:
    """Test relational modes"""

    def setup_method(self):
        self.tmpdir = Path(tempfile.mkdtemp())
        # Initialize manifest first
        from persona.core.manifest import ManifestManager
        ManifestManager(self.tmpdir).write(ManifestManager(self.tmpdir).read())

        from persona.relational.modes import ModeManager
        self.manager = ModeManager(self.tmpdir)

    def teardown_method(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_default_modes(self):
        """Test that default modes exist"""
        modes = self.manager.list_modes()
        # Should have at least default mode from templates
        assert len(modes) >= 1

    def test_get_active(self):
        """Test getting active mode"""
        active = self.manager.get_active_mode()
        assert isinstance(active, str)
        assert len(active) > 0

    def test_activate(self):
        """Test activating a mode"""
        modes = self.manager.list_modes()
        if len(modes) > 1:
            target = modes[1].name
            success = self.manager.activate(target)
            assert success
            assert self.manager.get_active_mode() == target

    def test_activate_nonexistent(self):
        """Test activating a non-existent mode"""
        success = self.manager.activate("nonexistent_mode")
        assert not success


class TestFingerprint:
    """Test style fingerprint"""

    def setup_method(self):
        self.tmpdir = Path(tempfile.mkdtemp())
        from persona.sublingual.profiler import StyleProfiler
        self.profiler = StyleProfiler(self.tmpdir)

    def teardown_method(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_extract_features(self):
        """Test feature extraction"""
        text = "I am a person who values honesty. I believe in truth and justice. I think that kindness is important."
        fp = self.profiler._extract_features(text)

        assert fp.avg_sentence_length > 0
        assert fp.first_person_ratio > 0
        assert fp.neg_word_ratio >= 0

    def test_build_and_load(self):
        """Test building and loading baseline"""
        text = "I am a test. I write in a certain style. My sentences are short. I use first person a lot."
        fp = self.profiler.build_baseline(text)

        assert fp is not None
        assert fp.avg_sentence_length > 0

        loaded = self.profiler.load_baseline()
        assert loaded is not None
        assert loaded.avg_sentence_length == fp.avg_sentence_length

    def test_similarity(self):
        """Test similarity calculation"""
        text1 = "I am a person who values honesty above all else. I believe in truth and justice for everyone."
        text2 = "I value honesty very much. I think truth is important and justice matters to me."
        text3 = "The quick brown fox jumps over the lazy dog. Programming is fun with Python and JavaScript."

        fp1 = self.profiler._extract_features(text1)
        fp2 = self.profiler._extract_features(text2)
        fp3 = self.profiler._extract_features(text3)

        sim12 = self.profiler._calculate_similarity(fp1, fp2)
        sim13 = self.profiler._calculate_similarity(fp1, fp3)

        # Similar texts should have higher similarity
        assert sim12 > sim13

    def test_validate_output(self):
        """Test output validation"""
        baseline_text = "I am a person who values honesty. I believe in truth. I think kindness matters."
        self.profiler.build_baseline(baseline_text)

        similar_text = "I value honesty a lot. I believe truth is important. I think kindness is good."
        valid, sim = self.profiler.validate_output(similar_text, threshold=0.5)
        assert isinstance(valid, bool)
        assert 0 <= sim <= 1


class TestDiffEngine:
    """Test evolution diff engine"""

    def setup_method(self):
        self.tmpdir = Path(tempfile.mkdtemp())
        # Initialize structure first
        from persona.core.templates import generate_initial_structure
        generate_initial_structure(self.tmpdir)

        from persona.evolution.diff_engine import DiffEngine
        self.engine = DiffEngine(self.tmpdir)

    def teardown_method(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_list_pending_empty(self):
        """Test listing pending diffs when empty"""
        pending = self.engine.list_pending()
        assert isinstance(pending, list)

    def test_scan_empty_source(self):
        """Test scanning empty source directory"""
        source_dir = self.tmpdir / "empty_notes"
        source_dir.mkdir()

        patches = self.engine.scan_and_diff(source_dir)
        assert isinstance(patches, list)
