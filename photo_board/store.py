"""앨범 저장·읽기 — Qt 없이 도는 파일 입출력.

앨범 하나 = 폴더 하나:
    <자료 폴더>/albums/<id>/album.json   이름·사진 경로·칸 위치(0~1 비율)
    <자료 폴더>/albums/<id>/preview.png  메인 화면용 미리보기 (화면 쪽에서 저장)

사진 원본은 복사하지 않고 경로만 적는다.
자료 폴더는 환경 변수 PHOTO_BOARD_DATA 로 바꿀 수 있다(시험용).
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path


def data_root() -> Path:
    env = os.environ.get("PHOTO_BOARD_DATA")
    return Path(env) if env else Path(__file__).resolve().parent / "data"


def albums_root() -> Path:
    return data_root() / "albums"


def album_dir(album_id: str) -> Path:
    return albums_root() / album_id


def preview_path(album_id: str) -> Path:
    return album_dir(album_id) / "preview.png"


def new_id() -> str:
    base = time.strftime("%Y%m%d-%H%M%S")
    album_id, n = base, 1
    while album_dir(album_id).exists():
        n += 1
        album_id = f"{base}-{n}"
    return album_id


def save_album(album_id: str, name: str, items: list[dict], arranged: bool) -> Path:
    """items: [{"path": str, "rect": [x, y, w, h]}] (rect 는 0~1 비율)."""
    folder = album_dir(album_id)
    folder.mkdir(parents=True, exist_ok=True)
    data = {
        "id": album_id,
        "name": name.strip() or "이름 없는 앨범",
        "saved_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "arranged": bool(arranged),
        "items": [{"path": str(i["path"]), "rect": [float(v) for v in i["rect"]]} for i in items],
    }
    target = folder / "album.json"
    tmp = folder / "album.json.tmp"
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, target)
    return target


def load_album(album_id: str) -> dict:
    return json.loads((album_dir(album_id) / "album.json").read_text(encoding="utf-8"))


def list_albums() -> list[dict]:
    """저장된 앨범 목록, 최근에 저장한 것부터. 깨진 폴더는 건너뛴다."""
    root = albums_root()
    if not root.is_dir():
        return []
    albums = []
    for folder in root.iterdir():
        try:
            albums.append(load_album(folder.name))
        except (OSError, ValueError):
            continue
    albums.sort(key=lambda a: a.get("saved_at", ""), reverse=True)
    return albums
