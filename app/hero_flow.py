"""v1.0.5: AI-assistant style start for a page (same motion as the Imagens page).

At the start only a headline, the source bar (smaller, centred) and a one-line hint are shown.
When the user analyses or adds something the headline fades, the bar rises to the top and widens,
then the rest of the page fades in under it. The page's own widgets are not rebuilt: they are only
hidden while the start screen is up, so every existing control and behaviour stays as it was.
With "reduce motion" on (or before the window is shown) the change is immediate.
"""
from PySide6.QtCore import QEasingCurve, QEvent, QObject, Qt, QVariantAnimation
from PySide6.QtWidgets import QGraphicsOpacityEffect, QLabel, QSizePolicy, QVBoxLayout, QWidget
from . import motion as M   # c037: the motion rule

from .motion import SLOW as _SLOW
DURATION = _SLOW   # c037: the motion rule
REVEAL = 360


class HeroFlow(QObject):
    def __init__(self, viewport, layout, bar, headline, hint, rest, width=680, keep_bar=True, extra=None, margin=48):
        super().__init__(bar)
        self.viewport = viewport; self.bar = bar; self.rest = list(rest); self.hero_width = width
        self.keep_bar = keep_bar; self.margin = margin; self.hero = False; self._anim = None; self._reveal = None; self._end = None
        index = layout.indexOf(bar)
        layout.removeWidget(bar)
        self.top = QWidget(); self.top.setObjectName('heroTop')
        self.top.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        bar.setSizePolicy(bar.sizePolicy().horizontalPolicy(), QSizePolicy.Policy.Fixed)
        self.on_reveal = None
        box = self.box = QVBoxLayout(self.top); box.setContentsMargins(0, 0, 0, 0); box.setSpacing(0)
        self.space = QWidget(); self.space.setFixedHeight(0); box.addWidget(self.space)
        self.head_box = QWidget(); head = QVBoxLayout(self.head_box); head.setContentsMargins(0, 0, 0, 18)
        self.headline = QLabel(headline); self.headline.setObjectName('heroTitle'); self.headline.setAlignment(Qt.AlignmentFlag.AlignCenter)
        from .theme import qss
        self.headline.setStyleSheet(qss('font-size:28px;font-weight:600;'))
        head.addWidget(self.headline); box.addWidget(self.head_box)
        box.addWidget(bar)
        self.hint_box = QWidget(); hint_layout = QVBoxLayout(self.hint_box); hint_layout.setContentsMargins(0, 16, 0, 0); hint_layout.setSpacing(10)
        self.hint = QLabel(hint); self.hint.setObjectName('muted'); self.hint.setAlignment(Qt.AlignmentFlag.AlignCenter); self.hint.setWordWrap(True)
        hint_layout.addWidget(self.hint)
        if extra is not None: hint_layout.addWidget(extra, 0, Qt.AlignmentFlag.AlignHCenter)
        box.addWidget(self.hint_box)
        layout.insertWidget(index, self.top)
        self.head_box.hide(); self.hint_box.hide()
        viewport.installEventFilter(self)

    # ------------------------------------------------------------------ geometry
    def full_width(self):
        # from the viewport, never from our own container (its width follows the bar's fixed width)
        return max(240, self.viewport.width() - self.margin)

    def hero_space(self):
        used = self.head_box.sizeHint().height() + self.bar.sizeHint().height() + self.hint_box.sizeHint().height()
        return max(0, int((self.viewport.height() - used) / 2) - 48)

    def eventFilter(self, watched, event):
        if watched is self.viewport and event.type() == QEvent.Type.Resize and self.hero and self._anim is None:
            self.space.setFixedHeight(self.hero_space()); self.bar.setFixedWidth(min(self.hero_width, self.full_width()))
        return False

    # ------------------------------------------------------------------ states
    def enter(self, animate=True): self._go(True, animate)
    def leave(self, animate=True): self._go(False, animate)

    def _go(self, hero, animate):
        if hero == self.hero and self._anim is None: return
        from .completion_glow import reduce_motion
        self.hero = hero
        if self._anim is not None: self._anim.stop(); self._anim = None
        start = (self.space.height(), self.bar.width() if self.bar.isVisible() and self.bar.width() > 0 else self.full_width())
        end = (self.hero_space() if hero else 0, min(self.hero_width, self.full_width()) if hero else self.full_width())
        self._end = end
        if hero:
            for widget in self.rest: widget.hide()
            self.head_box.show(); self.hint_box.show(); self.bar.show()
        else:
            self.hint_box.hide()
        self.box.setAlignment(self.bar, Qt.AlignmentFlag.AlignHCenter)
        if not hero:
            # the page is there at once (fading in while the bar rises): code and keyboard focus
            # can use it immediately, nothing waits for the animation
            self.reveal(animate and not reduce_motion() and self.viewport.isVisible())
        if not animate or reduce_motion() or not self.viewport.isVisible():
            self._apply(end, 1.0 if hero else 0.0); self._done(); return
        animation = QVariantAnimation(self); animation.setDuration(DURATION); animation.setEasingCurve(M.smooth())
        animation.setStartValue(0.0); animation.setEndValue(1.0)
        def step(value):
            t = float(value)
            self._apply((start[0] + (end[0] - start[0]) * t, start[1] + (end[1] - start[1]) * t), t if hero else 1 - t)
        animation.valueChanged.connect(step); animation.finished.connect(self._done)
        self._anim = animation; animation.start()

    def _opacity(self, widget, value):
        effect = widget.graphicsEffect()
        if not isinstance(effect, QGraphicsOpacityEffect):
            effect = QGraphicsOpacityEffect(widget); widget.setGraphicsEffect(effect)
        effect.setOpacity(max(0.0, min(1.0, value)))

    def _apply(self, geometry, visible):
        self.space.setFixedHeight(round(geometry[0])); self.bar.setFixedWidth(round(geometry[1]))
        self._opacity(self.headline, visible)
        self.head_box.setMaximumHeight(round(self.head_box.sizeHint().height() * max(0.0, min(1.0, visible))))
        if not self.keep_bar: self._opacity(self.bar, visible)

    def _done(self):
        self._anim = None
        self._apply(self._end, 1.0 if self.hero else 0.0)
        if self.hero:
            self.headline.setGraphicsEffect(None)
            return
        self.head_box.hide()
        self.bar.setMinimumWidth(0); self.bar.setMaximumWidth(16777215)
        self.box.setAlignment(self.bar, Qt.AlignmentFlag(0))
        if not self.keep_bar: self.bar.hide(); self.bar.setGraphicsEffect(None)
        if self.on_reveal: self.on_reveal()

    def reveal(self, animate=True):
        """The page under the bar fades in (immediate with reduced motion)."""
        shown = [widget for widget in self.rest]
        for widget in shown: widget.show()
        if not animate: return
        for widget in shown: self._opacity(widget, 0.0)
        animation = QVariantAnimation(self); animation.setDuration(DURATION); animation.setEasingCurve(M.swap())
        animation.setStartValue(0.0); animation.setEndValue(1.0)
        animation.valueChanged.connect(lambda value: [self._opacity(widget, float(value)) for widget in shown])
        def clean():
            for widget in shown:
                if isinstance(widget.graphicsEffect(), QGraphicsOpacityEffect): widget.setGraphicsEffect(None)
        animation.finished.connect(clean)
        self._reveal = animation; animation.start()
