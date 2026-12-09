from src.curriculum.evs_service import load_school_evs_registry, load_school_evs_bundles


def test_registry_loads_five_exact_school_evs_catalogues():
    registry = load_school_evs_registry()
    bundles = load_school_evs_bundles(registry)
    assert len(bundles) == 5
    assert set(bundles) == {
        ("CBSE", "CLASS_6", "2026-27", "english"),
        ("CBSE", "CLASS_9", "2026-27", "english"),
        ("CBSE", "CLASS_10", "2026-27", "english"),
        ("CISCE", "CLASS_9", "2026-27", "english"),
        ("CISCE", "CLASS_10", "2026-27", "english"),
    }
    assert all(not row["validation_issues"] for row in bundles.values())


def test_school_banks_have_stage_specific_difficulty_guidance():
    bundles = load_school_evs_bundles(load_school_evs_registry())
    assert bundles[("CBSE", "CLASS_6", "2026-27", "english")]["bank"]["difficulty_guidance"] == ["Easy", "Medium"]
    assert bundles[("CBSE", "CLASS_9", "2026-27", "english")]["bank"]["difficulty_guidance"] == ["Medium", "Hard"]


def test_karnataka_remains_pending_until_class_specific_evs_source_is_verified():
    registry = load_school_evs_registry()
    assert not any(row["board_code"] == "KARNATAKA_STATE" for row in registry["imported_catalogues"])
    assert any(row["board_code"] == "KARNATAKA_STATE" for row in registry["pending_scopes"])


def test_secondary_curriculum_entries_use_source_units_not_invented_chapter_numbers():
    from pathlib import Path
    import json

    root = Path(__file__).resolve().parents[1]
    for relative in (
        "data/curricula/evs/cbse/class_09_2026_27_english.json",
        "data/curricula/evs/cbse/class_10_2026_27_english.json",
        "data/curricula/evs/cisce/class_09_2026_27_english.json",
        "data/curricula/evs/cisce/class_10_2026_27_english.json",
    ):
        catalogue = json.loads((root / relative).read_text(encoding="utf-8"))
        assert "source_units" in catalogue
        assert "source_chapters" not in catalogue
        assert catalogue["source_units"]
        assert all("chapter_number" not in unit for unit in catalogue["source_units"])
