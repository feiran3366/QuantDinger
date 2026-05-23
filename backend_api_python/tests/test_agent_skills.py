"""Tests for SkillsLoader: skill discovery, descriptions, and content retrieval.

SkillsLoader loads SKILL.md files from bundled skills directories and
user-created skills directories. Tests use the actual bundled skills
directory or temporary mock directories.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest


# ── SkillsLoader Initialization ──


class TestSkillsLoaderInit:
    """Tests for SkillsLoader constructor and directory loading."""

    def test_init_with_valid_dir(self):
        """Test SkillsLoader loads skills from bundled directory."""
        from app.services.agent.skills import SkillsLoader
        skills_dir = Path(__file__).resolve().parent.parent / "app" / "services" / "agent" / "skills"
        loader = SkillsLoader(skills_dir=skills_dir)
        assert loader.skills_dir == skills_dir
        assert isinstance(loader.skills, list)

    def test_init_with_empty_dir(self):
        """Test SkillsLoader with empty directory produces empty list."""
        from app.services.agent.skills import SkillsLoader
        with tempfile.TemporaryDirectory() as tmpdir:
            loader = SkillsLoader(skills_dir=Path(tmpdir))
            assert loader.skills == []

    def test_init_with_nonexistent_dir(self):
        """Test SkillsLoader with nonexistent directory produces empty list."""
        from app.services.agent.skills import SkillsLoader
        loader = SkillsLoader(skills_dir=Path("/nonexistent/path"))
        assert loader.skills == []

    def test_init_default_dir(self):
        """Test SkillsLoader defaults to agent/skills/ directory."""
        from app.services.agent.skills import SkillsLoader
        loader = SkillsLoader()
        expected_dir = Path(__file__).resolve().parent.parent / "app" / "services" / "agent" / "skills"
        assert loader.skills_dir.resolve() == expected_dir.resolve()


class TestSkillsDescriptions:
    """Tests for SkillsLoader.get_descriptions."""

    def test_get_descriptions_returns_string(self):
        """Test get_descriptions returns a non-empty string when skills exist."""
        from app.services.agent.skills import SkillsLoader
        skills_dir = Path(__file__).resolve().parent.parent / "app" / "services" / "agent" / "skills"
        loader = SkillsLoader(skills_dir=skills_dir)
        desc = loader.get_descriptions()
        assert isinstance(desc, str)
        # If skills exist, description should contain something
        if loader.skills:
            assert len(desc) > 0

    def test_descriptions_empty_when_no_skills(self):
        """Test get_descriptions returns '(no skills)' when empty."""
        from app.services.agent.skills import SkillsLoader
        with tempfile.TemporaryDirectory() as tmpdir:
            loader = SkillsLoader(skills_dir=Path(tmpdir))
            desc = loader.get_descriptions()
            assert desc == "(no skills)"

    def test_descriptions_include_categories(self):
        """Test descriptions output is grouped by category headers."""
        from app.services.agent.skills import SkillsLoader
        skills_dir = Path(__file__).resolve().parent.parent / "app" / "services" / "agent" / "skills"
        loader = SkillsLoader(skills_dir=skills_dir)
        if loader.skills:
            desc = loader.get_descriptions()
            # Category headers appear as "### <category>"
            assert "###" in desc

    def test_descriptions_with_mock_skills(self):
        """Test descriptions format with controlled mock skills."""
        from app.services.agent.skills import SkillsLoader, _load_skill_dir

        with tempfile.TemporaryDirectory() as tmpdir:
            # Create two skill directories
            strat_dir = Path(tmpdir) / "momentum"
            strat_dir.mkdir()
            (strat_dir / "SKILL.md").write_text(
                "---\nname: momentum\ndescription: Momentum strategy\ncategory: strategy\n---\n\nMomentum body.",
                encoding="utf-8",
            )
            data_dir = Path(tmpdir) / "data_fetch"
            data_dir.mkdir()
            (data_dir / "SKILL.md").write_text(
                "---\nname: data_fetch\ndescription: Fetch market data\ncategory: data-source\n---\n\nData fetch body.",
                encoding="utf-8",
            )

            loader = SkillsLoader(skills_dir=Path(tmpdir), user_skills_dir=None)
            desc = loader.get_descriptions()
            assert "### strategy" in desc
            assert "### data-source" in desc
            assert "momentum" in desc
            assert "data_fetch" in desc


class TestSkillsContent:
    """Tests for SkillsLoader.get_content."""

    def test_get_content_for_existing_skill(self):
        """Test get_content returns XML-wrapped body for existing skill."""
        from app.services.agent.skills import SkillsLoader

        with tempfile.TemporaryDirectory() as tmpdir:
            skill_dir = Path(tmpdir) / "momentum"
            skill_dir.mkdir()
            (skill_dir / "SKILL.md").write_text(
                "---\nname: momentum\ndescription: desc\ncategory: strategy\n---\n\nFull strategy docs.",
                encoding="utf-8",
            )

            loader = SkillsLoader(skills_dir=Path(tmpdir), user_skills_dir=None)
            content = loader.get_content("momentum")
            assert '<skill name="momentum">' in content
            assert "Full strategy docs." in content
            assert "</skill>" in content

    def test_get_content_nonexistent_skill(self):
        """Test get_content returns error for unknown skill."""
        from app.services.agent.skills import SkillsLoader

        with tempfile.TemporaryDirectory() as tmpdir:
            loader = SkillsLoader(skills_dir=Path(tmpdir), user_skills_dir=None)
            content = loader.get_content("nonexistent_skill")
            assert content.startswith("Error:")
            assert "nonexistent_skill" in content

    def test_get_content_from_bundled_skills(self):
        """Test get_content works with actual bundled skills."""
        from app.services.agent.skills import SkillsLoader
        skills_dir = Path(__file__).resolve().parent.parent / "app" / "services" / "agent" / "skills"
        loader = SkillsLoader(skills_dir=skills_dir)

        if loader.skills:
            first_skill = loader.skills[0]
            content = loader.get_content(first_skill.name)
            assert '<skill name="' in content
            assert first_skill.name in content


class TestSkillDataclass:
    """Tests for Skill dataclass and load_support_file."""

    def test_skill_fields(self):
        """Test Skill dataclass has expected fields."""
        from app.services.agent.skills import Skill
        s = Skill(name="test", description="desc", category="other", body="body text")
        assert s.name == "test"
        assert s.description == "desc"
        assert s.category == "other"
        assert s.body == "body text"
        assert s.dir_path is None

    def test_load_support_file_existing(self):
        """Test load_support_file reads a supporting file."""
        from app.services.agent.skills import Skill

        with tempfile.TemporaryDirectory() as tmpdir:
            skill_dir = Path(tmpdir)
            (skill_dir / "examples.md").write_text("Example content", encoding="utf-8")

            s = Skill(name="test", dir_path=skill_dir)
            content = s.load_support_file("examples.md")
            assert content == "Example content"

    def test_load_support_file_nonexistent(self):
        """Test load_support_file returns None for missing file."""
        from app.services.agent.skills import Skill
        s = Skill(name="test", dir_path=Path("/nonexistent"))
        assert s.load_support_file("missing.md") is None

    def test_load_support_file_no_dir_path(self):
        """Test load_support_file returns None when dir_path is None."""
        from app.services.agent.skills import Skill
        s = Skill(name="test")
        assert s.load_support_file("anything.md") is None


class TestLoadSkillDir:
    """Tests for _load_skill_dir helper."""

    def test_load_valid_skill_dir(self):
        """Test loading a skill directory with SKILL.md."""
        from app.services.agent.skills import _load_skill_dir

        with tempfile.TemporaryDirectory() as tmpdir:
            skill_dir = Path(tmpdir)
            (skill_dir / "SKILL.md").write_text(
                "---\nname: my_skill\ndescription: A test skill\ncategory: tool\n---\n\nSkill body text.",
                encoding="utf-8",
            )
            skill = _load_skill_dir(skill_dir)
            assert skill is not None
            assert skill.name == "my_skill"
            assert skill.description == "A test skill"
            assert skill.category == "tool"
            assert skill.body == "Skill body text."

    def test_load_dir_without_skill_file(self):
        """Test loading a directory without SKILL.md returns None."""
        from app.services.agent.skills import _load_skill_dir

        with tempfile.TemporaryDirectory() as tmpdir:
            result = _load_skill_dir(Path(tmpdir))
            assert result is None

    def test_load_dir_with_empty_name(self):
        """Test loading a SKILL.md with empty name returns None."""
        from app.services.agent.skills import _load_skill_dir

        with tempfile.TemporaryDirectory() as tmpdir:
            (Path(tmpdir) / "SKILL.md").write_text(
                "---\nname: \ndescription: desc\n---\n\nBody.",
                encoding="utf-8",
            )
            result = _load_skill_dir(Path(tmpdir))
            assert result is None