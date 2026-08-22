"""TDD: manifest graph traversal and blast-radius computation."""

from __future__ import annotations

from typing import Any


def make_manifest(
    nodes: dict[str, str],
    child_map: dict[str, list[str]],
    resource_types: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Build a minimal dbt-manifest-like structure.

    ``nodes`` maps unique_id -> checksum. ``resource_types`` overrides the
    default ("model") per unique_id.
    """
    resource_types = resource_types or {}
    return {
        "nodes": {
            uid: {
                "resource_type": resource_types.get(uid, "model"),
                "checksum": {"checksum": checksum},
            }
            for uid, checksum in nodes.items()
        },
        "child_map": child_map,
    }


class TestChangedAssets:
    def test_identical_manifests_have_no_changes(self) -> None:
        from metricguard.lineage import changed_assets

        m = make_manifest(
            {"model.a.stg_orders": "c1", "model.a.mart_revenue": "c2"},
            {"model.a.stg_orders": ["model.a.mart_revenue"], "model.a.mart_revenue": []},
        )

        changed = changed_assets(m, m)

        assert changed.added == []
        assert changed.removed == []
        assert changed.modified == []

    def test_modified_model_detected_by_checksum(self) -> None:
        from metricguard.lineage import changed_assets

        base = make_manifest(
            {"model.a.stg_orders": "c1", "model.a.mart_revenue": "c2"},
            {},
        )
        head = make_manifest(
            {"model.a.stg_orders": "CHANGED", "model.a.mart_revenue": "c2"},
            {},
        )

        changed = changed_assets(base, head)

        assert changed.modified == ["model.a.stg_orders"]
        assert changed.added == [] and changed.removed == []

    def test_added_and_removed_models(self) -> None:
        from metricguard.lineage import changed_assets

        base = make_manifest({"model.a.old_mart": "c1"}, {})
        head = make_manifest({"model.a.new_mart": "c2"}, {})

        changed = changed_assets(base, head)

        assert sorted(changed.added) == ["model.a.new_mart"]
        assert sorted(changed.removed) == ["model.a.old_mart"]

    def test_test_nodes_are_ignored(self) -> None:
        from metricguard.lineage import changed_assets

        base = make_manifest(
            {"test.a.unique_order_id": "t1"},
            {},
            resource_types={"test.a.unique_order_id": "test"},
        )
        head = make_manifest(
            {"test.a.unique_order_id": "T-EDITED"},
            {},
            resource_types={"test.a.unique_order_id": "test"},
        )

        changed = changed_assets(base, head)

        assert changed.modified == []


class TestDownstream:
    def test_downstream_closure_bfs_diamond(self) -> None:
        from metricguard.lineage import downstream

        # stg -> (mid1, mid2) -> mart   (diamond)
        child_map = {
            "model.a.stg": ["model.a.mid1", "model.a.mid2"],
            "model.a.mid1": ["model.a.mart"],
            "model.a.mid2": ["model.a.mart"],
            "model.a.mart": [],
        }

        result = downstream(["model.a.stg"], child_map)

        assert set(result) == {"model.a.mart", "model.a.mid1", "model.a.mid2"}
        assert len(result) == len(set(result))

    def test_downstream_excludes_start(self) -> None:
        from metricguard.lineage import downstream

        child_map = {"model.a.x": ["model.a.y"], "model.a.y": []}

        assert downstream(["model.a.x"], child_map) == ["model.a.y"]

    def test_removed_asset_has_no_children_but_is_reported(self) -> None:
        from metricguard.lineage import downstream

        result = downstream(["model.a.gone"], {})

        assert result == []


class TestAffectedAssets:
    def test_affected_includes_changed_and_downstream_sorted(self) -> None:
        from metricguard.lineage import affected_assets

        base = make_manifest(
            {
                "model.a.stg_orders": "c1",
                "model.a.mart_revenue": "c2",
                "model.a.unrelated": "c3",
            },
            {
                "model.a.stg_orders": ["model.a.mart_revenue"],
                "model.a.mart_revenue": [],
                "model.a.unrelated": [],
            },
        )
        head = make_manifest(
            {
                "model.a.stg_orders": "EDITED",
                "model.a.mart_revenue": "c2",
                "model.a.unrelated": "c3",
            },
            {
                "model.a.stg_orders": ["model.a.mart_revenue"],
                "model.a.mart_revenue": [],
                "model.a.unrelated": [],
            },
        )

        affected = affected_assets(base, head)

        assert affected == [
            "model.a.mart_revenue",
            "model.a.stg_orders",
        ]

    def test_removed_model_lists_downstream_as_warning_surface(self) -> None:
        from metricguard.lineage import affected_assets

        base = make_manifest(
            {"model.a.src": "c1", "model.a.mart": "c2"},
            {"model.a.src": ["model.a.mart"], "model.a.mart": []},
        )
        head = make_manifest(
            {"model.a.mart": "c2"},
            {"model.a.mart": []},
        )

        affected = affected_assets(base, head)

        assert affected == ["model.a.mart", "model.a.src"]
