"""사진판 시험 — 화면 없이(offscreen) 끝까지 돈다.

실행(저장소 맨 위 폴더에서):
    python -X utf8 -m unittest photo_board.tests.test_photo_board -v
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
_TMP = tempfile.TemporaryDirectory()
os.environ["PHOTO_BOARD_DATA"] = str(Path(_TMP.name) / "data")

from PySide6.QtCore import QMimeData, QPoint, QPointF, Qt, QUrl  # noqa: E402
from PySide6.QtGui import QColor, QDropEvent, QImage  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from photo_board import store  # noqa: E402
from photo_board.app import STYLE, MainWindow  # noqa: E402
from photo_board.layout import grid_rects  # noqa: E402

APP = QApplication.instance() or QApplication(sys.argv)
APP.setStyleSheet(STYLE)
SHOT_DIR = os.environ.get("PHOTO_BOARD_SHOTS")  # 주면 화면 캡처를 여기에 남긴다


def make_photos(folder: Path, n: int) -> list[str]:
    folder.mkdir(parents=True, exist_ok=True)
    sizes = [(400, 300), (300, 400), (500, 500), (640, 360)]
    paths = []
    for i in range(n):
        w, h = sizes[i % len(sizes)]
        img = QImage(w, h, QImage.Format_RGB32)
        img.fill(QColor.fromHsv(int(i * 360 / n), 200, 230))
        path = folder / f"photo_{i:02d}.png"
        img.save(str(path))
        paths.append(str(path))
    return paths


class LayoutTest(unittest.TestCase):
    def test_grid_fills_area_without_gap_or_overlap(self):
        for n in (1, 2, 3, 5, 7, 12, 13, 30):
            for w, h in ((1000, 600), (600, 1000), (777, 333)):
                rects = grid_rects(n, w, h)
                self.assertEqual(len(rects), n)
                self.assertEqual(sum(cw * ch for _, _, cw, ch in rects), w * h, (n, w, h))
                for x, y, cw, ch in rects:
                    self.assertTrue(cw > 0 and ch > 0 and x >= 0 and y >= 0 and x + cw <= w and y + ch <= h)
                for i, a in enumerate(rects):
                    for b in rects[i + 1:]:
                        overlap = (min(a[0] + a[2], b[0] + b[2]) > max(a[0], b[0])
                                   and min(a[1] + a[3], b[1] + b[3]) > max(a[1], b[1]))
                        self.assertFalse(overlap, (n, w, h, a, b))

    def test_empty(self):
        self.assertEqual(grid_rects(0, 100, 100), [])


class FlowTest(unittest.TestCase):
    """끌어다 놓기 → 자동 배열 → 저장하기 → 메인 화면 → 다시 열기."""

    def shot(self, window, name):
        if SHOT_DIR:
            Path(SHOT_DIR).mkdir(parents=True, exist_ok=True)
            window.grab().save(str(Path(SHOT_DIR) / name))

    def test_drop_arrange_save_home_reopen(self):
        photos = make_photos(Path(_TMP.name) / "photos", 7)
        window = MainWindow()
        window.show()
        APP.processEvents()
        self.assertIs(window.pages.currentWidget(), window.home)
        self.assertIs(window.home.stack.currentWidget(), window.home.empty)
        self.shot(window, "1_home_empty.png")

        window.home.new_btn.click()
        board = window.board.board
        self.assertIs(window.pages.currentWidget(), window.board)
        self.assertFalse(window.board.save_btn.isEnabled())

        # 실제 끌어다 놓기와 같은 dropEvent 를 보낸다
        mime = QMimeData()
        mime.setUrls([QUrl.fromLocalFile(p) for p in photos])
        board.dropEvent(QDropEvent(QPointF(300, 200), Qt.CopyAction, mime, Qt.LeftButton, Qt.NoModifier))
        APP.processEvents()
        self.assertEqual(len(board.items), 7)
        self.assertFalse(board.arranged)
        self.shot(window, "2_dropped.png")

        window.board.arrange_btn.click()
        APP.processEvents()
        self.assertTrue(board.arranged)
        area = sum(board._pixel_rect(i).width() * board._pixel_rect(i).height() for i in board.items)
        self.assertEqual(area, board.width() * board.height())  # 판을 꽉 채움
        # 판 어디를 찍어도 사진이 있다(배경이 보이지 않는다)
        image = board.grab().toImage()
        for x in range(5, image.width(), 40):
            for y in range(5, image.height(), 40):
                self.assertNotEqual(image.pixelColor(QPoint(x, y)).name(), "#1f2125", (x, y))
        self.shot(window, "3_arranged.png")

        window.board.name_edit.setText("시험 앨범")
        window.board.save_btn.click()
        APP.processEvents()
        self.assertIs(window.pages.currentWidget(), window.home)  # 저장하면 메인 화면으로
        self.assertEqual(window.home.list.count(), 1)
        card = window.home.list.item(0)
        self.assertIn("시험 앨범", card.text())
        self.assertIn("사진 7장", card.text())
        album_id = card.data(Qt.UserRole)
        self.assertTrue(store.preview_path(album_id).is_file())
        self.assertEqual(len(store.load_album(album_id)["items"]), 7)
        self.shot(window, "4_home_album.png")

        # 카드를 눌러 다시 열면 같은 배열이 돌아온다
        window.home.open_album.emit(album_id)
        APP.processEvents()
        self.assertIs(window.pages.currentWidget(), window.board)
        self.assertEqual(len(board.items), 7)
        self.assertTrue(board.arranged)
        self.assertEqual(window.board.name_edit.text(), "시험 앨범")

        # 같은 앨범을 다시 저장해도 앨범이 늘지 않는다
        window.board.save_btn.click()
        APP.processEvents()
        self.assertEqual(window.home.list.count(), 1)
        window.close()

    def test_missing_photo_is_skipped(self):
        photos = make_photos(Path(_TMP.name) / "photos_missing", 3)
        album_id = store.new_id() + "-m"
        store.save_album(album_id, "빠진 사진", [{"path": p, "rect": [0, 0, 0.3, 0.3]} for p in photos]
                         + [{"path": str(Path(_TMP.name) / "없는_사진.png"), "rect": [0, 0, 0.3, 0.3]}], True)
        window = MainWindow()
        window.show()
        window.home.open_album.emit(album_id)
        APP.processEvents()
        self.assertEqual(len(window.board.board.items), 3)
        self.assertIn("1장", window.board.info.text())
        window.close()

    def test_non_image_files_are_ignored(self):
        text = Path(_TMP.name) / "note.txt"
        text.write_text("x", encoding="utf-8")
        window = MainWindow()
        window.show()
        window.home.new_btn.click()
        self.assertEqual(window.board.board.add_paths([str(text)]), 0)
        self.assertFalse(window.board.save_btn.isEnabled())
        window.close()


if __name__ == "__main__":
    unittest.main()
