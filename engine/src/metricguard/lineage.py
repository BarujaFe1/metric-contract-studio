"""Lineage and blast radius derived from dbt manifests."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from typing import Any

TRACKED_RESOURCE_TYPES = {"model", "seed"}


@dataclass(frozen=True)
class ChangedAssets:
    added: list[str]
    removed: list[str]
    modified: list[str]

    def all(self) -> list[str]:
        return sorted([*self.added, *self.removed, *self.modified])


def _tracked_checksums(manifest: dict[str, Any]) -> dict[str, str]:
    nodes = manifest.get("nodes", {}) if isinstance(manifest, dict) else {}
    result: dict[str, str] = {}
    for uid, node in nodes.items():
        if not isinstance(node, dict):
            continue
        if node.get("resource_type") not in TRACKED_RESOURCE_TYPES:
            continue
        checksum = node.get("checksum")
        checksum_value = (
            checksum.get("checksum", "") if isinstance(checksum, dict) else ""
        )
        result[uid] = str(checksum_value)
    return result


def changed_assets(base_manifest: dict[str, Any], head_manifest: dict[str, Any]) -> ChangedAssets:
    """Diff tracked assets between two manifests by checksum."""
    base_nodes = _tracked_checksums(base_manifest)
    head_nodes = _tracked_checksums(head_manifest)

    added = sorted(set(head_nodes) - set(base_nodes))
    removed = sorted(set(base_nodes) - set(head_nodes))
    modified = sorted(
        uid for uid in set(base_nodes) & set(head_nodes) if base_nodes[uid] != head_nodes[uid]
    )
    return ChangedAssets(added=added, removed=removed, modified=modified)


def downstream(starts: list[str], child_map: dict[str, list[str]]) -> list[str]:
    """BFS closure over ``child_map`` starting at ``starts`` (excluded from result).

    Deterministic: returns a sorted list without duplicates.
    """
    visited: set[str] = set()
    queue: deque[str] = deque()
    start_set = set(starts)
    for start in sorted(start_set):
        for child in child_map.get(start, []):
            if child not in start_set and child not in visited:
                visited.add(child)
                queue.append(child)

    while queue:
        current = queue.popleft()
        for child in child_map.get(current, []):
            if child not in start_set and child not in visited:
                visited.add(child)
                queue.append(child)

    return sorted(visited)


def affected_assets(
    base_manifest: dict[str, Any], head_manifest: dict[str, Any]
) -> list[str]:
    """Changed assets plus everything downstream of them (union of both graphs)."""
    changed = changed_assets(base_manifest, head_manifest)
    starts = changed.all()

    merged_child_map: dict[str, list[str]] = {}
    for source in (base_manifest, head_manifest):
        if isinstance(source, dict):
            for parent, children in (source.get("child_map") or {}).items():
                existing = merged_child_map.setdefault(parent, [])
                for child in children or []:
                    if child not in existing:
                        existing.append(child)

    return sorted({*starts, *downstream(starts, merged_child_map)})
