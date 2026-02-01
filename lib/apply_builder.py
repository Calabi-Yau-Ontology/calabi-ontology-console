from __future__ import annotations

from typing import Any

from .timeutil import now_rfc3339


def build_apply_payload(
  *,
  event_selections: dict[str, str | None],
  mention_selections: dict[str, str | None],
  replace_active: bool,
) -> dict[str, Any]:
  decided_at = now_rfc3339()

  event_rows = [
    {
      "eventId": event_id,
      "oClassId": oclass_id,
      "source": "human",
      "decidedAt": decided_at,
      "active": True,
    }
    for event_id, oclass_id in event_selections.items()
    if oclass_id
  ]

  concept_rows = []
  for mention_key, oclass_id in mention_selections.items():
    if not oclass_id:
      continue
    if "::" not in mention_key:
      continue
    concept_type, concept_name = mention_key.split("::", 1)
    concept_rows.append(
      {
        "conceptType": concept_type,
        "conceptName": concept_name,
        "oClassId": oclass_id,
        "source": "human",
        "decidedAt": decided_at,
        "active": True,
      }
    )

  return {
    "oClassesUpsert": [],
    "subclassEdgesUpsert": [],
    "classificationsUpsert": concept_rows,
    "eventClassificationsUpsert": event_rows,
    "replaceActive": bool(replace_active),
  }
