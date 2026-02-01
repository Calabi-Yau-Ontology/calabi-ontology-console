from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class LeafOption:
  id: str
  label: str


def _oclass_label(o: dict[str, Any]) -> str:
  label = o.get("labelKo") or o.get("labelEn") or o.get("id") or ""
  oid = o.get("id") or ""
  if not oid:
    return str(label)
  if label and label != oid:
    return f"{label} ({oid})"
  return str(oid)


def compute_leaf_ids(snapshot: dict[str, Any]) -> set[str]:
  classes: list[dict[str, Any]] = list(snapshot.get("oClasses") or [])
  edges: list[dict[str, Any]] = list(snapshot.get("subclassEdges") or [])
  all_ids = {str(c.get("id")) for c in classes if c.get("id")}
  parent_ids = {str(e.get("parentId")) for e in edges if e.get("parentId")}
  return {oid for oid in all_ids if oid not in parent_ids}


def leaf_options_by_facet(snapshot: dict[str, Any], facet: str) -> list[LeafOption]:
  leaf_ids = compute_leaf_ids(snapshot)
  classes: list[dict[str, Any]] = list(snapshot.get("oClasses") or [])
  opts: list[LeafOption] = []
  for c in classes:
    oid = c.get("id")
    if not oid:
      continue
    if str(oid) not in leaf_ids:
      continue
    if (c.get("facet") or "") != facet:
      continue
    opts.append(LeafOption(id=str(oid), label=_oclass_label(c)))
  opts.sort(key=lambda x: x.label)
  return opts
