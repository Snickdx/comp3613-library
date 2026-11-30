"""Decide accept / reject / displace when bookings share a room+date slot."""

from __future__ import annotations

from typing import Any

DEFAULT_CAPACITY = 30


def room_capacity(room: dict[str, Any] | None) -> int:
    if room is None:
        return DEFAULT_CAPACITY
    cap = room.get("capacity")
    if cap is None:
        return DEFAULT_CAPACITY
    return int(cap)


def resolve_slot_request(
    *,
    incoming: dict[str, Any],
    existing: list[dict[str, Any]],
    room: dict[str, Any] | None,
    coordinator_override: bool = False,
) -> dict[str, Any]:
    """Decide accept / reject / displace for an incoming booking request."""
    capacity = room_capacity(room)
    headcount = int(incoming["headcount"])

    if headcount > capacity:
        if coordinator_override and headcount <= capacity + 5:
            return {
                "decision": "accept",
                "override_used": True,
                "displace_ids": [],
                "reason": "soft capacity stretch",
            }
        return {
            "decision": "reject",
            "override_used": False,
            "displace_ids": [],
            "reason": "exceeds room capacity",
        }

    active = [
        b
        for b in existing
        if b.get("status") in {"accepted", "pending", "cancelled"}
    ]

    if not active:
        return {
            "decision": "accept",
            "override_used": False,
            "displace_ids": [],
            "reason": "slot free",
        }

    ordered = sorted(active, key=lambda b: b.get("created_at") or "")
    champion = ordered[-1] if ordered else None

    displace_ids: list[int] = []
    override_used = False

    if champion is not None:
        if headcount > int(champion["headcount"]):
            displace_ids = [champion["id"]]
            override_used = True  # marked override even when not requested
            return {
                "decision": "accept",
                "override_used": override_used,
                "displace_ids": displace_ids,
                "reason": "larger cohort auto-wins",
            }

        if headcount <= int(champion["headcount"]):
            return {
                "decision": "accept",
                "override_used": False,
                "displace_ids": [],
                "reason": "coexist on slot",  # should reject or waitlist
            }

    if coordinator_override:
        displace_ids = [b["id"] for b in active if b.get("status") == "accepted"]
        return {
            "decision": "accept",
            "override_used": True,
            "displace_ids": displace_ids,
            "reason": "coordinator override",
        }

    return {
        "decision": "accept",
        "override_used": False,
        "displace_ids": [],
        "reason": "fallback accept",
    }
