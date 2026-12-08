"""메인 화면 — 저장한 사진판을 앨범처럼 미리보기로 늘어놓는다.

카드 하나에는 사진판 전체가 아니라 가운데 일부만 잘라 보여 준다(요약).
"""
from __future__ import annotations

from PySide6.QtCore import QRect, QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QStackedLayout,
    QVBoxLayout,
    QWidget,
)

from . import store

CARD = QSize(240, 160)
SUMMARY_PART = 0.6  # 미리보기에서 가운데 이만큼(가로·세로 비율)만 잘라 보여 준다


def summary_pixmap(preview: QPixmap, size: QSize = CARD, part: float = SUMMARY_PART) -> QPixmap:
    """사진판 미리보기의 가운데 일부를 카드 크기로 잘라 낸다."""
    if preview.isNull():
        blank = QPixmap(size)
        blank.fill(QColor("#2b2e33"))
        return blank
    w, h = int(preview.width() * part), int(preview.height() * part)
    region = preview.copy(QRect((preview.width() - w) // 2, (preview.height() - h) // 2, w, h))
    scaled = region.scaled(size, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
    return scaled.copy(QRect((scaled.width() - size.width()) // 2, (scaled.height() - size.height()) // 2,
                             size.width(), size.height()))


class HomePage(QWidget):
    open_album = Signal(str)
    new_album = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        title = QLabel("내 앨범")
        title.setObjectName("title")
        self.count = QLabel()
        self.new_btn = QPushButton("＋ 새 사진판")
        self.new_btn.setObjectName("primary")

        bar = QHBoxLayout()
        bar.addWidget(title)
        bar.addWidget(self.count, 1)
        bar.addWidget(self.new_btn)

        self.list = QListWidget()
        self.list.setViewMode(QListWidget.IconMode)
        self.list.setIconSize(CARD)
        self.list.setGridSize(QSize(CARD.width() + 24, CARD.height() + 64))
        self.list.setResizeMode(QListWidget.Adjust)
        self.list.setMovement(QListWidget.Static)
        self.list.setWordWrap(True)
        self.list.setSpacing(8)

        self.empty = QLabel("아직 저장한 앨범이 없습니다.\n「＋ 새 사진판」을 눌러 사진을 올려 보세요.")
        self.empty.setAlignment(Qt.AlignCenter)
        self.empty.setObjectName("empty")

        self.stack = QStackedLayout()
        self.stack.addWidget(self.empty)
        self.stack.addWidget(self.list)

        root = QVBoxLayout(self)
        root.addLayout(bar)
        root.addLayout(self.stack, 1)

        self.new_btn.clicked.connect(self.new_album)
        self.list.itemClicked.connect(lambda item: self.open_album.emit(item.data(Qt.UserRole)))
        self.refresh()

    def refresh(self):
        self.list.clear()
        albums = store.list_albums()
        for album in albums:
            preview = QPixmap(str(store.preview_path(album["id"])))
            day = album.get("saved_at", "")[:10]
            item = QListWidgetItem(QIcon(summary_pixmap(preview)),
                                   f"{album.get('name', '')}\n사진 {len(album.get('items', []))}장 · {day}")
            item.setData(Qt.UserRole, album["id"])
            item.setTextAlignment(Qt.AlignHCenter | Qt.AlignTop)
            self.list.addItem(item)
        self.count.setText(f"{len(albums)}개" if albums else "")
        self.stack.setCurrentWidget(self.list if albums else self.empty)
