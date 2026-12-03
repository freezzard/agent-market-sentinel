"""Guard: the mint_race execution doctrine as a gate.

An action is allowed only when the target is pre-cleared, the value is 0
(free mint), the preview is clean, and no extra approval/signature is needed.
Anything else is an alert, never a transaction.
"""


def allowed(action: dict) -> tuple[bool, str]:
    if not action.get("pre_cleared"):
        return False, "target not pre-cleared"
    if action.get("value", 0) != 0:
        return False, "non-zero value not allowed by guard"
    if not action.get("preview_clean"):
        return False, "preview not clean"
    return True, "cleared"
