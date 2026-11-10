"""v1.0.3: widget.style() guard (macOS bundle returned a stale QWidgetItem wrapper while measuring the layout)."""
import os, unittest
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from unittest.mock import patch
from PySide6.QtWidgets import QApplication, QComboBox, QStyle, QWidgetItem


class StyleGuard(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.app = QApplication.instance() or QApplication([])

    def test_stale_wrapper_falls_back_to_the_app_style(self):
        from app.theme import style_of
        box = QComboBox(); self.addCleanup(box.deleteLater)
        self.assertIsInstance(style_of(box), QStyle)
        with patch.object(QComboBox, 'style', lambda self: QWidgetItem(box)):
            self.assertIs(style_of(box), QApplication.style())
        with patch.object(QComboBox, 'style', side_effect=RuntimeError('deleted')):
            self.assertIs(style_of(box), QApplication.style())


if __name__ == '__main__':
    unittest.main()
