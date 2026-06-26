import sys
import tempfile
import shutil
from pathlib import Path

import pytest

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))


class TestExporters:
    """Test all platform exporters"""

    def setup_method(self):
        self.tmpdir = Path(tempfile.mkdtemp())
        # Initialize full persona
        from persona.core.templates import generate_initial_structure
        from persona.core.security import SecurityManager
        from persona.core.models import IdentityCore
        from persona.core.manifest import ManifestManager

        generate_initial_structure(self.tmpdir)

        security = SecurityManager(self.tmpdir)
        security.generate_all_keys()

        core = IdentityCore(
            name="Test User",
            core_values=["Honesty", "Curiosity", "Kindness"],
            absolute_boundaries=["Never lie", "Never cause harm"],
        )
        security.save_immutable_core(core)

        manifest = ManifestManager(self.tmpdir).read()
        ManifestManager(self.tmpdir).write(manifest)

    def teardown_method(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_ollama_exporter(self):
        """Test Ollama Modelfile export"""
        from persona.exporters.platform import OllamaExporter

        exporter = OllamaExporter(self.tmpdir)
        output = exporter.export()

        assert isinstance(output, str)
        assert len(output) > 0
        assert "FROM" in output
        assert "SYSTEM" in output
        assert "Test User" in output

    def test_claude_exporter(self):
        """Test Claude custom instructions export"""
        from persona.exporters.platform import ClaudeExporter

        exporter = ClaudeExporter(self.tmpdir)
        output = exporter.export()

        assert isinstance(output, str)
        assert len(output) > 0
        assert "About Me" in output
        assert "How I Want You To Respond" in output

    def test_cursor_exporter(self):
        """Test Cursor .cursorrules export"""
        from persona.exporters.platform import CursorExporter

        exporter = CursorExporter(self.tmpdir)
        output = exporter.export()

        assert isinstance(output, str)
        assert len(output) > 0
        assert "cursorrules" in output.lower() or "Coding Guidelines" in output

    def test_generic_exporter(self):
        """Test generic text prompt export"""
        from persona.exporters.platform import GenericPromptExporter

        exporter = GenericPromptExporter(self.tmpdir)
        output = exporter.export()

        assert isinstance(output, str)
        assert len(output) > 0
        assert "Test User" in output

    def test_export_with_mode(self):
        """Test export with specific mode"""
        from persona.exporters.platform import GenericPromptExporter

        exporter = GenericPromptExporter(self.tmpdir)
        output_default = exporter.export()
        output_work = exporter.export(mode_name="work")

        assert isinstance(output_work, str)
        assert len(output_work) > 0
        # Work mode should be different from default
        assert output_default != output_work

    def test_exporter_factory(self):
        """Test exporter factory function"""
        from persona.exporters.platform import get_exporter

        for fmt in ["ollama", "claude", "cursor", "text"]:
            exporter = get_exporter(fmt, self.tmpdir)
            assert exporter is not None
            output = exporter.export()
            assert isinstance(output, str)
            assert len(output) > 0

    def test_exporter_factory_invalid(self):
        """Test exporter factory with invalid format"""
        from persona.exporters.platform import get_exporter

        with pytest.raises(ValueError):
            get_exporter("invalid_format", self.tmpdir)

    def test_runtime_build_prompt(self):
        """Test personality runtime prompt building"""
        from persona.core.runtime import PersonalityRuntime

        runtime = PersonalityRuntime(self.tmpdir)
        prompt = runtime.build_system_prompt()

        assert isinstance(prompt, str)
        assert len(prompt) > 0
        assert "L0" in prompt or "IDENTITY" in prompt.upper() or "Test User" in prompt

    def test_runtime_with_mode(self):
        """Test runtime prompt with different modes"""
        from persona.core.runtime import PersonalityRuntime

        runtime = PersonalityRuntime(self.tmpdir)
        prompt_default = runtime.build_system_prompt()
        prompt_friendly = runtime.build_system_prompt(mode_name="friendly")

        assert isinstance(prompt_friendly, str)
        assert len(prompt_friendly) > 0
        # Different modes should produce different prompts
        assert prompt_default != prompt_friendly
