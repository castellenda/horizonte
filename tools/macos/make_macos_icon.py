"""Draw the macOS app icon (1024 px) from the official vector logo (assets/horizonte-logo.svg) on Apple's
icon grid: an 824 px continuous-corner body centred on a 1024 canvas, with a soft shadow.
v1.0.3: new approved logo (gradients, rounded corners, aligned X) rendered straight from the SVG, so every
size is sharp; the old icon was a 256 px PNG upscaled to 1024 and drawn edge to edge (~24 % larger than
other apps in the Dock).
Usage: python3 make_macos_icon.py <logo.svg> <out.png>      (PySide6; supersampled 4x for clean edges)"""
import math, os, sys
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import QByteArray, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QLinearGradient, QPainter, QPainterPath
from PySide6.QtSvg import QSvgRenderer

SS = 4; N = 1024 * SS; BODY = 824 * SS
TOP, BOTTOM = QColor('#24262B'), QColor('#131417')     # graphite body (app's dark window family)
LOGO_SPAN = 0.80                                       # logo width relative to the body
LOGO_BOX = QRectF(2, 5.5, 48, 40.5)                    # the mark's extent inside its 52x52 viewBox


def squircle(cx, cy, half, n=5.0, steps=720):
    """Superellipse |x|^n + |y|^n = 1: the continuous-curvature corners of macOS icons."""
    path = QPainterPath()
    for i in range(steps):
        t = 2 * math.pi * i / steps; c, s = math.cos(t), math.sin(t)
        p = QPointF(cx + half * math.copysign(abs(c) ** (2 / n), c), cy + half * math.copysign(abs(s) ** (2 / n), s))
        path.moveTo(p) if i == 0 else path.lineTo(p)
    path.closeSubpath(); return path


def draw(svg_path):
    app = QGuiApplication.instance() or QGuiApplication(['icon'])
    img = QImage(N, N, QImage.Format.Format_ARGB32_Premultiplied); img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img); p.setRenderHint(QPainter.RenderHint.Antialiasing)
    body = squircle(N / 2, N / 2, BODY / 2)
    for k in range(24, 0, -1):                          # soft shadow below the body (Apple template)
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(0, 0, 0, 5))
        p.drawPath(squircle(N / 2, N / 2 + 12 * SS, BODY / 2 + k * SS * 0.6))
    g = QLinearGradient(0, (N - BODY) / 2, 0, (N + BODY) / 2); g.setColorAt(0, TOP); g.setColorAt(1, BOTTOM)
    p.setBrush(g); p.drawPath(body)
    p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(QColor(255, 255, 255, 22)); p.drawPath(squircle(N / 2, N / 2, BODY / 2 - SS))
    scale = BODY * LOGO_SPAN / LOGO_BOX.width()
    target = QRectF(N / 2 - (LOGO_BOX.center().x()) * scale, N / 2 - (LOGO_BOX.center().y()) * scale, 52 * scale, 52 * scale)
    QSvgRenderer(QByteArray(open(svg_path, 'rb').read())).render(p, target)
    p.end()
    return img.scaled(1024, 1024, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)


if __name__ == '__main__':
    draw(sys.argv[1]).save(sys.argv[2]); print('icon', sys.argv[2])
