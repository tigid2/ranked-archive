# 경량 리포트 도구 (12-07)

Claude Code 없이 일반 Claude 채팅만으로 리포트를 판마다 한 번에 받는 가벼운 방식이에요. 지금은 쓰지 않고, 필요할 때 꺼내 쓰려고 준비해 둔 거예요.
Claude Code(저장소 복제, 명령 실행) 없이도 리포트를 만들 수 있게, **계산은 PC가 하고 Claude는 판단 글만** 써요.

```
게임 끝 → 기록 프로그램이 기록을 올리고 '경기 기록 갱신' 실행 (원래 하던 것)
        → after_game.py: 갱신이 끝나면 git pull → 붙여넣을 글을 클립보드에 + 알림
나      → Claude "롤 복기" 프로젝트 새 대화에 Ctrl+V, Enter → 답의 복사 버튼
        → after_game.py가 복사를 알아채고 apply.py 실행 → 리포트가 브라우저로 열려요
```

내가 하는 일은 붙여넣기, Enter, 복사 버튼 세 번이에요. 한 판에 Claude 메시지 1개만 써요.

## 처음 한 번 준비
1. PC에 Git과 Python이 있어야 해요(기록 프로그램이 이미 Python을 써요).
2. 저장소를 PC에 받아요. 예: `C:\Users\tstor\Documents\기타\아카이브\ranked-archive`
   `git clone https://github.com/tigid2/ranked-archive.git`
3. `tools\lite\설치.bat`을 한 번 실행해요(fonttools, brotli).
4. 기록 프로그램 폴더의 `config.json`에 한 줄을 더해요:
   `"report_repo": "C:\\Users\\tstor\\Documents\\기타\\아카이브\\ranked-archive"`
   그리고 새 `logger.py`(저장소 `logger/logger.py`)로 바꿔요.
5. claude.ai에서 프로젝트 "롤 복기"를 만들고 `프로젝트_지침.md`의 글을 지침에 붙여넣어요.
6. (선택) `tools\lite\settings.json`에 `{"claude_url": "프로젝트 주소"}`를 넣으면 준비가 끝날 때 그 페이지를 열어 줘요.

## 손으로 할 때
- `리포트_복사.bat` (또는 `python tools/lite/pack.py [KR_...]`): 붙여넣을 글을 클립보드에
- `리포트_만들기.bat` (또는 `python tools/lite/apply.py`): 클립보드의 Claude 답으로 리포트 만들기

## 지키는 것
- 비공개 판 피드백은 저장소에 올리지 않아요. `private-feedback/`(올리지 않는 폴더)과 PC 작업 폴더 `feedback\`, `reports\`에만 둬요.
- 공개 판은 apply.py가 올릴지 물어봐요(`--push`면 묻지 않고 올려요).
- 가운뎃점은 apply.py가 쉼표로 바꿔요. 죽음 수가 다르거나 칸이 비면 "[고쳐 주세요]" 글을 클립보드에 넣어 줘요.
- 게임 중에는 클립보드 지켜보기를 멈추고, 알림도 게임이 끝난 뒤에 띄워요(렉 X).
- 노드(node)는 PC에 없어도 돼요. 화면은 워크플로 "리포트 만들기"가 `tools/report/template/app_single.html`로 미리 빌드해 둬요.
