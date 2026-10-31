"""0.5 reference palette and native Qt styling."""
STYLE = '''
QWidget { color: #edf2f8; font-family: "Segoe UI"; font-size: 15px; }
QMainWindow, QWidget#shell, QWidget#mainPage { background: #101821; }
QFrame#sidebar { background: #0c131c; border-right: 1px solid #24313f; }
QFrame#sidebar QLabel { background: transparent; }
QLabel#brandName { font-size: 24px; font-weight: 650; }
QLabel#brandSub { color: #a6b9ce; font-size: 21px; }
QLabel#version { color: #7f96ae; font-size: 11px; }
QLabel#pageTitle { font-size: 40px; font-weight: 700; }
QLabel#pageSubtitle { color: #95abc1; font-size: 17px; }
QLabel#title { font-size: 19px; font-weight: 600; }
QLabel#author { color: #99aec6; font-size: 15px; }
QLabel#muted { color: #9fb1c5; font-size: 14px; }
QLabel#fieldLabel { color: #b2c3d7; font-size: 14px; }
QLabel#platform { color: #c5d2e2; background: #263241; border-radius: 12px; padding: 5px 14px; font-size: 13px; }
QLabel#operationTitle { font-size: 22px; font-weight: 650; }
QLabel#operationCaption { color: #91a6bd; font-size: 16px; }
QLabel#metrics { color: #b3c4d7; font-size: 16px; }
QLabel#sidebarTagline { color: #afc1d6; font-size: 17px; }
QFrame#panel, QFrame#progressCard, QFrame#historyRow {
 background: #192330; border: 1px solid #2b3a49; border-radius: 13px;
}
QFrame#panel QLabel, QFrame#progressCard QLabel, QFrame#historyRow QLabel { background: transparent; border: none; }
QFrame#panel QLabel#platform { background: #263241; border-radius: 12px; }
QFrame#otherOptions { background: #121c27; border: 1px solid #1e2c3a; border-radius: 13px; }
QFrame#separator { background: #304151; border: none; max-height: 1px; }
QLineEdit, QComboBox {
 background: #0e1721; color: #eff3f8; border: 1px solid #35495c;
 border-radius: 7px; padding: 12px 14px; font-size: 16px; selection-background-color: #315c50;
}
QLineEdit:focus, QComboBox:focus { border-color: #62e9ad; }
QComboBox { padding-right: 30px; }
QFrame#quickPreferences QComboBox { padding:5px 6px; padding-right:16px; font-size:14px; }
QFrame#quickPreferences QComboBox::drop-down { width:16px; }
QComboBox::drop-down { border: none; width: 28px; }
QComboBox QAbstractItemView { background: #1b2836; color: #edf3f8; selection-background-color: #315b50; padding: 4px; }
QComboBox:disabled, QLineEdit:disabled { color: #74879a; border-color: #2c3a49; }
QFrame#urlField { background: #0c141e; border: 1px solid #3b5065; border-radius: 8px; }
QLineEdit#urlInput { border: none; background: transparent; padding: 0; font-size: 16px; }
QPushButton {
 background: #273343; border: 1px solid #3b4e61; border-radius: 8px;
 color: #edf3fa; padding: 12px 18px; font-size: 16px; font-weight: 600;
}
QPushButton:hover { background: #314255; border-color: #527087; }
QPushButton:pressed { background: #1e2c3b; }
QPushButton#primary { background: #62e9ad; color: #0a251a; border: 1px solid #76edb9; }
QPushButton#secondary:disabled { background: #273343; color: #a8bbd0; border-color: #3b4e61; }
QPushButton#primary:hover { background: #80f2bd; border-color: #a4f9d3; }
QPushButton:disabled { color: #708398; background: #202c3a; border-color: #2e3d4e; }
QPushButton#primary:disabled { background: #2c5144; color: #96b7a6; border-color: #345a4c; }
QPushButton#ghost { background: transparent; border: none; color: #a4b8cf; padding: 4px; }
QPushButton#repeat { background: #1d2a38; color: #a8bbd0; border-color: #2d3c4d; }
QPushButton#nav { background: transparent; border: none; text-align: left; color: #abc0d7; font-size: 17px; padding: 14px 18px; border-left: 4px solid transparent; }
QPushButton#nav:checked { background: #183032; color: #f2f7f9; border-left: 4px solid #62e9ad; }
QPushButton#nav:hover { background: #172633; }
QPushButton#historyAction { padding: 7px; background: #223242; }
QPushButton#audioOption, QPushButton#futureOption { text-align: left; padding: 10px 14px; background: #1b2836; border: 1px solid #2d4052; font-weight: 400; font-size:14px; }
QPushButton#audioOption:hover { border-color: #62e9ad; background: #243b40; }
QPushButton#futureOption:disabled { background: #17212d; color: #9baabd; border-color: #293643; }
QProgressBar { background: #0c1822; border: 1px solid #304c4b; border-radius: 6px; min-height: 13px; max-height: 13px; }
QProgressBar::chunk { background: #62e9ad; border-radius: 5px; }
QPlainTextEdit { background: #0d1620; color: #a9bdd2; border: 1px solid #30465b; border-radius: 6px; padding: 7px; font-size: 12px; }
QToolButton { color: #a9bfd6; border: none; background: transparent; padding: 5px 0; font-size: 13px; }
QToolButton:hover { color: #79f1ba; }
QCheckBox { color: #b6c9df; padding: 4px; }
QTableWidget { background: #121e2b; alternate-background-color: #182636; border: 1px solid #30465b; border-radius: 6px; gridline-color: #2a3c4e; selection-background-color: #285543; font-size: 12px; }
QHeaderView::section { background: #243344; color: #c1d2e5; border: none; padding: 8px; font-size: 12px; }
QScrollArea, QStackedWidget { border: none; background: transparent; }
QScrollArea > QWidget > QWidget { background: transparent; }
QScrollBar:vertical { background: #101821; width: 9px; margin: 1px; }
QScrollBar::handle:vertical { background: #314559; border-radius: 4px; min-height: 35px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: none; }
QToolTip { background: #26384b; color: #f2f7fc; border: 1px solid #527087; padding: 5px; }
'''

# Scoped styling: compact transcription selector only.
STYLE += """
QPushButton[compact="true"] { padding:5px 10px; font-size:14px; border-radius:6px; }
QComboBox[compact="true"], QLineEdit[compact="true"] { padding:5px 10px; padding-right:28px; font-size:14px; }
QLabel#queueTitle { font-size:14px; font-weight:600; }
QLabel#queueHeading { font-size:16px; font-weight:650; }
QFrame#panel QLabel#queueIcon { background:#253c4c; border-radius:5px; }
QPushButton#queueFilter { padding:2px 0; background:transparent; border:none; color:#a4b8cf; font-size:13px; font-weight:400; }
QPushButton#queueFilter:checked { color:#62e9ad; font-weight:650; }
QPushButton#queueFilter:hover { color:#80f2bd; }
QTableWidget#centralQueue { background:#192330; border:none; border-radius:0; selection-background-color:#192330; }
QTableWidget#centralQueue QProgressBar { min-height:5px; max-height:5px; border-radius:3px; }
QFrame#panel QLabel#queueStatus { background:#243b4d; color:#b9cce0; border-radius:5px; padding:5px 8px; font-size:12px; }
QFrame#sourceSwitch { background:#0e1721; border:1px solid #35495c; border-radius:9px; }
QPushButton#sourceSegment { background:transparent; color:#b2c3d7; border:none; border-radius:6px; padding:4px 10px; font-size:14px; }
QPushButton#sourceSegment:checked { background:#203e36; color:#62e9ad; }
QPushButton#sourceSegment:hover { background:#263b40; }
QPushButton#sourceSegment:disabled { color:#74879a; }
QComboBox QAbstractItemView { border:1px solid #35495c; border-radius:0; padding:0; outline:0; }
QComboBox QAbstractItemView::item { padding:5px 10px; }
QWidget#queueCell { background:#15232f; border-bottom:1px solid #304151; }
QWidget#queueCell[active="true"] { background:#19332f; }
QWidget#queueCell QLabel { border:none; background:transparent; }
QMenu { background:#1b2836; border:1px solid #35495c; padding:4px; }
QMenu::item { padding:8px 16px; }
QMenu::item:selected { background:#315b50; }
"""
