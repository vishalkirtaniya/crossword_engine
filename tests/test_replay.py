import pytest

from pathlib import Path

from crossword_engine.api.replay import ReplayManager


@pytest.fixture
def manager(tmp_path):

    results_dir = tmp_path / "results"
    final_dir = results_dir / "final"

    final_dir.mkdir(parents=True)

    return ReplayManager(results_dir)


def test_list_datasets(manager):

    final_dir = manager.results_dir / "final"

    (final_dir / "final-1.json").write_text(
        '{"grid": [], "plays": []}',
        encoding="utf-8",
    )

    datasets = manager.list_datasets()

    assert len(datasets) == 1
    assert datasets[0]["id"] == "final-1"


def test_create_events(manager):

    final_dir = manager.results_dir / "final"

    puzzle = {
        "grid": [],
        "plays": [
            {
                "persona": "sports_fan",
                "attempts": [{"answer": "CRICKET"}],
                "words_solved": 1,
                "gave_up": False,
            }
        ],
    }

    (final_dir / "final-1.json").write_text(
        __import__("json").dumps(puzzle),
        encoding="utf-8",
    )

    events = manager.create_events("final-1")

    assert len(events) == 7

    assert events[0]["stage"] == "creator"
    assert events[1]["stage"] == "validator"
    assert events[2]["stage"] == "grid_builder"

    assert events[3]["event_type"] == "started"
    assert events[4]["event_type"] == "attempt"
    assert events[5]["event_type"] == "completed"

    assert events[6]["stage"] == "learning"
