"""Horizon's motion rule (canvas "Transições: hoje × novo", 30/11), based on transitions.dev.

Every animation in the app takes its duration, curve, distance and scale from here - no loose numbers.
Not wired into the screens yet: the app switches to it only after the mockup is approved.

Rules
1. Nothing lasts more than 500 ms.
2. Closing takes about 60% of opening (open 400 -> close 250).
3. Pieces in a sequence wait STAGGER (40 ms) or MICRO (80 ms) for each other, never 300-600 ms.
4. A click never waits for an animation to finish.
5. Small movements: up to 12 px, down to 96% of the size.
6. With "reduce motion" on in the system, everything is instant (chat_widgets.calm()).
7. Messages keep the "sending" spring (yours from the right, Horizon's from the left), only shorter.
8. Height and content move together: nothing opens an empty space to fill it afterwards.
9. Blur is optional; on for testing (BLUR = True, canvas 30/11).
10. Cards are never clipped: the space opens with no mask and the whole card rises with a fade.
"""
from PySide6.QtCore import QEasingCurve, QPointF

# Durations (ms)
STAGGER = 40       # between pieces that enter one after another
MICRO = 80         # small waits, a delay before a tooltip
QUICK = 150        # closing a menu or dialog, swapping a text
FAST = 250         # opening a menu, swapping an icon, sliding tabs, closing a card or player
MEDIUM = 350       # closing a panel, opening the player
SLOW = 400         # opening a panel or a card
EMPHASIS = 500     # "Concluído", the check, the moments that should be noticed
LONGEST = EMPHASIS

# Distances (px) and scales
SHIFT_MICRO, SHIFT, SHIFT_MEDIUM = 4, 8, 12
SCALE_LARGE, SCALE_MEDIUM, SCALE_SMALL, SCALE_TINY = .96, .97, .98, .99
BLUR_SMALL, BLUR_MEDIUM = 2, 3   # imitated with ghost pictures (no QGraphicsEffect on macOS)
BLUR = True                      # rule 9: on for testing (the user: "vamos testar com ele")
MESSAGE = 450                    # rule 7: the message spring (was 600)
SEQUENCE = (0, 140, 220, 260)    # message -> reply -> video card -> options (was 120 -> 660 -> 980 -> 1450)


def _bezier(x1, y1, x2, y2):
    curve = QEasingCurve(QEasingCurve.Type.BezierSpline)
    curve.addCubicBezierSegment(QPointF(x1, y1), QPointF(x2, y2), QPointF(1.0, 1.0))
    return curve


def smooth():
    """Opening, closing and moving: starts quickly, settles for a long time."""
    return _bezier(.22, 1, .36, 1)


def swap():
    """Text or icon swapped in place."""
    return QEasingCurve(QEasingCurve.Type.InOutSine)


def bounce():
    """A light overshoot: the check, a badge."""
    return _bezier(.34, 1.36, .64, 1)


def linear():
    """Continuous movement: loading, shimmer."""
    return QEasingCurve(QEasingCurve.Type.Linear)


# Pairs (open, close) for the main pieces of the app
PANEL = (SLOW, FAST)          # the transcription box in front of the conversation
CARD = (SLOW, QUICK)          # cards entering the chat
PLAYER = (MEDIUM, FAST)       # the player under the video card
BUBBLE = (FAST, QUICK)        # messages in the chat
TEXT_SWAP = (FAST, QUICK)     # "Transcrevendo..." -> "Concluído"


def closing(opening):
    """Rule 2: the duration of the way back."""
    return max(QUICK, int(round(opening * .6)))


def clamp(ms):
    """Rule 1: no animation longer than LONGEST."""
    return max(0, min(LONGEST, int(ms)))
