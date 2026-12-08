"""사진판 화면 — 사진을 끌어다 놓고, 자동 배열하고, 저장한다."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QPointF, QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QImageReader, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from . import store
from .layout import grid_rects

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".gif", ".webp", ".tif", ".tiff"}
MAX_SIDE = 1600  # 읽을 때 긴 변을 이만큼으로 줄여 메모리를 아낀다


def expand_paths(paths: list[str]) -> list[str]:
    """파일·폴더 목록에서 그림 파일만 골라낸다(폴더는 바로 아래만)."""
    out: list[str] = []
    for p in paths:
        path = Path(p)
        if path.is_dir():
            out += [str(c) for c in sorted(path.iterdir()) if c.suffix.lower() in IMAGE_EXTS]
        elif path.suffix.lower() in IMAGE_EXTS:
            out.append(str(path))
    return out


def load_pixmap(path: str) -> QPixmap:
    reader = QImageReader(path)
    reader.setAutoTransform(True)  # 휴대폰 사진 회전 정보 반영
    size = reader.size()
    if size.isValid() and max(size.width(), size.height()) > MAX_SIDE:
        reader.setScaledSize(size.scaled(MAX_SIDE, MAX_SIDE, Qt.KeepAspectRatio))
    return QPixmap.fromImage(reader.read())


@dataclass
class Item:
    path: str
    pixmap: QPixmap
    rect: QRectF  # 판 크기에 대한 0~1 비율


class BoardWidget(QWidget):
    """사진이 놓이는 판. 위치는 비율로 들고 있어 창 크기가 바뀌어도 따라간다."""

    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMinimumSize(480, 320)
        self.items: list[Item] = []
        self.arranged = False
        self._selected: Item | None = None
        self._grab_offset = QPointF()

    # ---- 자료 ----
    def clear(self):
        self.items, self.arranged, self._selected = [], False, None
        self.update()

    def add_paths(self, paths: list[str], pos: QPointF | None = None) -> int:
        """사진을 판에 올린다. 돌려주는 값은 실제로 올라간 장 수."""
        w, h = max(self.width(), 1), max(self.height(), 1)
        cx, cy = (pos.x() / w, pos.y() / h) if pos is not None else (0.5, 0.5)
        added = 0
        for path in expand_paths(paths):
            pix = load_pixmap(path)
            if pix.isNull():
                continue
            rw = 0.22
            rh = rw * w / h * pix.height() / pix.width()
            if rh > 0.6:
                rw, rh = rw * 0.6 / rh, 0.6
            step = 0.03 * (added % 10)
            x = min(max(cx - rw / 2 + step, 0.0), 1.0 - rw)
            y = min(max(cy - rh / 2 + step, 0.0), 1.0 - rh)
            self.items.append(Item(path, pix, QRectF(x, y, rw, rh)))
            added += 1
        if added:
            self.arranged = False
            self.changed.emit()
            self.update()
        return added

    def set_items(self, items: list[dict], arranged: bool) -> int:
        """저장된 앨범을 올린다. 사라진 사진은 건너뛰고 그 수를 돌려준다."""
        self.clear()
        missing = 0
        for it in items:
            pix = load_pixmap(it["path"]) if Path(it["path"]).is_file() else QPixmap()
            if pix.isNull():
                missing += 1
                continue
            self.items.append(Item(it["path"], pix, QRectF(*it["rect"])))
        self.arranged = arranged and not missing
        if arranged and missing:
            self.auto_arrange(notify=False)
        self.update()
        return missing

    def to_items(self) -> list[dict]:
        return [{"path": i.path, "rect": [i.rect.x(), i.rect.y(), i.rect.width(), i.rect.height()]} for i in self.items]

    # ---- 배열 ----
    def auto_arrange(self, *_args, notify: bool = True):
        """모든 사진을 판에 빈틈 없이 바둑판으로 채운다.

        notify=False 는 창 크기 변화처럼 사용자가 바꾼 것이 아닐 때(변경 표시 안 함)."""
        n = len(self.items)
        if not n:
            return
        w, h = max(self.width(), 1), max(self.height(), 1)
        aspects = sorted(i.pixmap.width() / i.pixmap.height() for i in self.items)
        cell_aspect = aspects[n // 2]  # 가운데 값: 사진이 덜 잘리는 칸 모양
        for item, (x, y, cw, ch) in zip(self.items, grid_rects(n, w, h, cell_aspect)):
            item.rect = QRectF(x / w, y / h, cw / w, ch / h)
        self.arranged = True
        self._selected = None
        if notify:
            self.changed.emit()
        self.update()

    def _pixel_rect(self, item: Item) -> QRect:
        w, h = self.width(), self.height()
        r = item.rect
        left, top = round(r.x() * w), round(r.y() * h)
        right, bottom = round((r.x() + r.width()) * w), round((r.y() + r.height()) * h)
        return QRect(left, top, right - left, bottom - top)

    # ---- 그리기 ----
    def paintEvent(self, _event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#1f2125"))
        if not self.items:
            p.setPen(QColor("#9aa0a6"))
            font = p.font()
            font.setPointSize(14)
            p.setFont(font)
            p.drawText(self.rect(), Qt.AlignCenter, "여기에 사진을 끌어다 놓으세요")
            return
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        for item in self.items:
            target = self._pixel_rect(item)
            if target.width() <= 0 or target.height() <= 0:
                continue
            # 칸을 꽉 채우도록 사진 가운데를 잘라 그린다
            scaled = item.pixmap.size().scaled(target.size(), Qt.KeepAspectRatioByExpanding)
            fx = item.pixmap.width() / scaled.width()
            sw, sh = target.width() * fx, target.height() * fx
            src = QRectF((item.pixmap.width() - sw) / 2, (item.pixmap.height() - sh) / 2, sw, sh)
            p.drawPixmap(QRectF(target), item.pixmap, src)
        if self._selected is not None:
            p.setPen(QPen(QColor("#4c9aff"), 3))
            p.drawRect(self._pixel_rect(self._selected).adjusted(1, 1, -2, -2))

    def resizeEvent(self, event):
        if self.arranged:
            self.auto_arrange(notify=False)  # 창 크기가 바뀌어도 꽉 찬 상태 유지
        super().resizeEvent(event)

    # ---- 끌어다 놓기 ----
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dragMoveEvent(self, event):
        event.acceptProposedAction()

    def dropEvent(self, event):
        paths = [u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()]
        self.add_paths(paths, event.position())
        event.acceptProposedAction()

    # ---- 손으로 옮기기·지우기 ----
    def _item_at(self, pos) -> Item | None:
        for item in reversed(self.items):
            if self._pixel_rect(item).contains(pos.toPoint()):
                return item
        return None

    def mousePressEvent(self, event):
        item = self._item_at(event.position())
        self._selected = item
        if item is not None:
            self.items.remove(item)
            self.items.append(item)  # 맨 위로
            self._grab_offset = event.position() - QPointF(self._pixel_rect(item).topLeft())
        self.setFocus()
        self.update()

    def mouseMoveEvent(self, event):
        if self._selected is None or not (event.buttons() & Qt.LeftButton):
            return
        top_left = event.position() - self._grab_offset
        r = self._selected.rect
        self._selected.rect = QRectF(top_left.x() / self.width(), top_left.y() / self.height(), r.width(), r.height())
        if self.arranged:
            self.arranged = False
        self.changed.emit()
        self.update()

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Delete, Qt.Key_Backspace) and self._selected is not None:
            self.items.remove(self._selected)  # 판에서만 뺀다. 원본 파일은 그대로
            self._selected = None
            if self.arranged:
                self.auto_arrange()
            self.changed.emit()
            self.update()
        else:
            super().keyPressEvent(event)


class BoardPage(QWidget):
    """사진판 + 위쪽 단추 줄."""

    saved = Signal(str)  # 앨범 id
    back = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.album_id: str | None = None
        self.dirty = False

        self.back_btn = QPushButton("← 앨범 목록")
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("앨범 이름")
        self.name_edit.setMaximumWidth(260)
        self.info = QLabel()
        self.add_btn = QPushButton("사진 추가")
        self.arrange_btn = QPushButton("자동 배열")
        self.save_btn = QPushButton("저장하기")
        self.save_btn.setObjectName("primary")

        bar = QHBoxLayout()
        bar.addWidget(self.back_btn)
        bar.addWidget(self.name_edit)
        bar.addWidget(self.info, 1)
        bar.addWidget(self.add_btn)
        bar.addWidget(self.arrange_btn)
        bar.addWidget(self.save_btn)

        self.board = BoardWidget()
        root = QVBoxLayout(self)
        root.addLayout(bar)
        root.addWidget(self.board, 1)

        self.back_btn.clicked.connect(self._on_back)
        self.add_btn.clicked.connect(self._on_add)
        self.arrange_btn.clicked.connect(self.board.auto_arrange)
        self.save_btn.clicked.connect(self.save)
        self.board.changed.connect(self._on_changed)
        self.name_edit.textEdited.connect(lambda _t: self._on_changed())
        self._refresh_info()

    def new_album(self):
        self.album_id = None
        self.name_edit.clear()
        self.board.clear()
        self.dirty = False
        self._refresh_info()

    def open_album(self, album_id: str):
        data = store.load_album(album_id)
        self.album_id = album_id
        self.name_edit.setText(data.get("name", ""))
        missing = self.board.set_items(data.get("items", []), data.get("arranged", False))
        self.dirty = False
        self._refresh_info(f"찾을 수 없는 사진 {missing}장은 뺐습니다" if missing else "")

    def _refresh_info(self, note: str = ""):
        n = len(self.board.items)
        text = f"사진 {n}장" if n else "사진을 끌어다 놓거나 「사진 추가」를 누르세요"
        self.info.setText(f"{text}   {note}" if note else text)
        self.arrange_btn.setEnabled(n > 0)
        self.save_btn.setEnabled(n > 0)

    def _on_changed(self):
        self.dirty = True
        self._refresh_info()

    def _on_add(self):
        exts = " ".join(f"*{e}" for e in sorted(IMAGE_EXTS))
        paths, _ = QFileDialog.getOpenFileNames(self, "사진 고르기", "", f"사진 ({exts})")
        if paths:
            self.board.add_paths(paths)

    def _on_back(self):
        if self.dirty and self.board.items:
            answer = QMessageBox.question(
                self, "저장하지 않은 변경", "저장하지 않고 목록으로 돌아갈까요?",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
            )
            if answer != QMessageBox.Yes:
                return
        self.back.emit()

    def save(self) -> str | None:
        """앨범을 저장하고 saved 신호를 보낸다. 사진이 없으면 아무것도 하지 않는다."""
        if not self.board.items:
            return None
        if self.album_id is None:
            self.album_id = store.new_id()
        self.board._selected = None
        self.board.repaint()
        store.save_album(self.album_id, self.name_edit.text(), self.board.to_items(), self.board.arranged)
        preview = self.board.grab().scaled(QSize(800, 800), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        preview.save(str(store.preview_path(self.album_id)), "PNG")
        self.dirty = False
        self.saved.emit(self.album_id)
        return self.album_id
