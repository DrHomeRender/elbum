"""창 하나에 메인 화면(앨범 목록)과 사진판 화면을 번갈아 보여 준다."""
from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication, QMainWindow, QStackedWidget

from .board import BoardPage
from .home import HomePage

STYLE = """
QWidget { background: #17181b; color: #e8eaed; font-size: 14px; }
QLabel#title { font-size: 22px; font-weight: 600; }
QLabel#empty { color: #9aa0a6; font-size: 16px; }
QPushButton { background: #2b2e33; border: 1px solid #3c4043; border-radius: 6px; padding: 7px 14px; }
QPushButton:hover { background: #363a40; }
QPushButton:disabled { color: #6b7075; }
QPushButton#primary { background: #2f6fed; border-color: #2f6fed; color: white; }
QPushButton#primary:hover { background: #4a83f0; }
QPushButton#primary:disabled { background: #2b2e33; border-color: #3c4043; color: #6b7075; }
QLineEdit { background: #202226; border: 1px solid #3c4043; border-radius: 6px; padding: 6px 8px; }
QListWidget { border: none; }
QListWidget::item { border-radius: 8px; padding: 6px; }
QListWidget::item:hover { background: #24262b; }
QListWidget::item:selected { background: #2b3a55; color: #e8eaed; }
"""


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("사진판")
        self.resize(1100, 720)
        self.home = HomePage()
        self.board = BoardPage()
        self.pages = QStackedWidget()
        self.pages.addWidget(self.home)
        self.pages.addWidget(self.board)
        self.setCentralWidget(self.pages)

        self.home.new_album.connect(self._new)
        self.home.open_album.connect(self._open)
        self.board.saved.connect(lambda _id: self._go_home())
        self.board.back.connect(self._go_home)

    def _new(self):
        self.board.new_album()
        self.pages.setCurrentWidget(self.board)

    def _open(self, album_id: str):
        self.board.open_album(album_id)
        self.pages.setCurrentWidget(self.board)

    def _go_home(self):
        self.home.refresh()
        self.pages.setCurrentWidget(self.home)


def main() -> int:
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLE)
    window = MainWindow()
    window.show()
    return app.exec()
