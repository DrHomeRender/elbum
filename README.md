# elbum — 사진판 (photo_board)

사진을 창에 끌어다 놓고, 「자동 배열」로 바둑판처럼 꽉 채우고, 「저장하기」로 앨범에 넣는 Qt 도구.

## 실행

```powershell
python -X utf8 -m photo_board
```

저장소 맨 위 폴더에서 실행한다. 필요한 것: Python 3.11, PySide6 (`pip install -r requirements.txt`, 6.12.1로 확인).

## 쓰는 법

1. 메인 화면(내 앨범)에서 「＋ 새 사진판」.
2. 탐색기에서 사진(또는 폴더)을 창에 끌어다 놓는다. 「사진 추가」로 골라도 된다.
3. 「자동 배열」 — 모든 사진이 빈틈 없이 바둑판으로 채워진다. 창 크기를 바꿔도 꽉 찬 상태가 유지된다.
   - 사진을 끌면 손으로 옮길 수 있다(옮기면 자동 배열이 풀림). 사진을 누르고 Delete 를 누르면 판에서 빠진다(원본 파일은 그대로).
4. 앨범 이름을 적고 「저장하기」 — 메인 화면으로 돌아가고 앨범 카드가 생긴다.
5. 카드는 사진판의 가운데 60%만 잘라 보여 주는 미리보기다. 카드를 누르면 다시 열려 고칠 수 있다.

## 구조

| 파일 | 하는 일 |
|---|---|
| `layout.py` | 바둑판 칸 계산(`grid_rects`). Qt 없음 |
| `store.py` | 앨범 저장·읽기. Qt 없음 |
| `board.py` | 사진판 화면(끌어다 놓기·자동 배열·저장) |
| `home.py` | 메인 화면(앨범 미리보기 목록). 요약 비율은 `SUMMARY_PART` |
| `app.py` | 창과 화면 전환 |

- 저장 위치: `photo_board\data\albums\<id>\album.json`(이름·사진 경로·칸 위치), `preview.png`(미리보기).
- 사진 원본은 복사하지 않고 경로만 적는다. 원본을 옮기거나 지우면 그 사진은 다시 열 때 빠진다.
- 앨범 지우기 단추는 없다. 지우려면 위 폴더를 직접 지운다.

## 시험

```powershell
python -X utf8 -m unittest photo_board.tests.test_photo_board -v
```

화면 없이 돈다(끌어다 놓기 → 자동 배열 → 저장 → 메인 화면 → 다시 열기). 통과 기준: `Ran 5 tests … OK`.
환경 변수 `PHOTO_BOARD_SHOTS=<폴더>`를 주면 단계별 화면 캡처를 남긴다(글자까지 보려면 `QT_QPA_PLATFORM=windows`도).
