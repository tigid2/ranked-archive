# 작업 도구

리포트 생성기, 분석 도구, 기록 프로그램 사본이 있어요. 필요한 파일만 꺼내 쓰고, 큰 파일은 함수 이름으로 grep해서 그 부분만 읽어요.

## 폴더
| 위치 | 내용 |
|---|---|
| `raw/` | 경기 원본(`*.json.gz`), 직접 넣은 게임 중 기록(`*.live.json`), 리플레이 1초 위치(`*.pos.json.gz`, PC의 `replay_worker.py`가 올림) |
| `analysis/` | `analyze.py` 분석 결과(`*.analysis.json`) |
| `feedback/` | 공개 판의 판별 피드백 글(`<경기ID>.json`). 공개하지 않는 판의 피드백은 저장소에 올리지 않아요. 원본은 PC `ranked-archive-workfiles\feedback\`에 두고, 리포트를 만들 때 `tools/report/private-feedback/`(저장소 제외)에 복사해서 써요. |
| `data/` | Data Dragon 데이터(`dd_*.json`), 리포트 지도 `map-rift-dark.svg`(사용자가 확정한 다크 미니맵), 오브젝트 아이콘 원본 `icons/*.svg`(사용자가 그림. 바꾸면 `python3 tools/make_sprite.py`로 화면 아이콘 묶음에 반영), 예전 흑백 지도 `map11_gray.png`(build2.py만 씀) |
| `tools/report/` | 리포트 데이터 만들기 `report_data.py`, artifact용 한 파일 `single.py`, 스타일 `report.css`(React 화면도 이 파일을 그대로 써요), 예전 생성기 `build2.py` |
| `web/` | React 리포트 화면(Vite). 빌드하면 `docs/report/`에 저장돼요. 실험 리포트는 `web/src/lab/`, 데이터는 `tools/report/lab_data.py`와 `site_data.py`(통계 사이트 숫자). 공개 사이트에는 안 나오고 artifact 한 파일로만 봐요. |
| `docs/report-data/` | 판별 리포트 데이터(`<경기ID>.json`, 닉네임 없음)와 목록 `index.json`. 화면이 열릴 때 읽어요. |
| `tools/index/` | 기록 목록(첫 페이지) 시안 |
| `tools/fonts/` | 리포트에 넣는 글꼴 2개(Pretendard, Archivo, 둘 다 OFL) |
| `tools/` | `analyze.py`(분석), `inline_img.py`(예전 생성기 결과에 아이콘을 넣어 한 파일로), `ds_build4.py`(디자인 시스템), `make_gray_map.py`(흑백 지도) |
| `benchmarks/` | 기준 데이터 요약(`<챔피언>.json`)과 판별 숫자 줄(`rows/<챔피언>.jsonl`). 워크플로 "기준 데이터 모으기"가 만들어요. 읽을 때는 요약 파일만 읽어요. |
| `logger/` | PC 기록 프로그램 사본. PC에서 실제로 돌아가는 건 `아카이브\lol-live-logger` 폴더예요. 토큰이 든 `config.json`은 저장소에 넣지 않아요. `replay_worker.py`는 게임 뒤 프로그램(리플레이 받기 → 디코딩 → 1초 위치 올리기), 점검은 `replay_check.bat`. 디코더(`decode.py`, 표, `rofl_extract.py`)는 공개 저장소에 넣지 않고 PC의 `Replays\rofl-decoder`에만 있어요. |

## 할 일별로 꺼낼 파일
| 할 일 | 필요한 파일 |
|---|---|
| 새 판 피드백 쓰기 | `analysis/<경기ID>.analysis.json`, 예시로 `feedback/KR_8448036968.json`, `knowledge/rules.md` (피드백 파일만 올리면 리포트는 워크플로가 다시 만들어요) |
| 리포트 숫자/계산 고치기 | `tools/report/report_data.py` |
| 리포트 화면/디자인 고치기 | `web/src/` 의 해당 섹션 파일, `tools/report/report.css` |
| 기록 목록(첫 페이지) | `tools/index/` |
| 디자인 시스템 artifact | `tools/ds_build4.py`, `tools/report/report.css` |
| 기록 프로그램 | `logger/` |

## 실행 방법
`pip install brotli fonttools pillow --break-system-packages`가 필요해요(한 파일 만들기 글꼴용). React 화면은 Node 22가 필요해요. 모두 저장소 맨 위에서 실행해요.
```
# 분석: 결과는 analysis/ 에 저장
python3 tools/analyze.py raw/KR_8448036968.json.gz Xayah raw/KR_8448036968.live.json data analysis

# 리포트 데이터: raw/ 의 모든 판을 다시 분석하고 docs/report-data/<경기ID>.json 을 만들어요(4판에 1초 안쪽)
python3 tools/report/report_data.py --all
python3 tools/report/report_data.py KR_8448036968        # 한 판만

# React 화면 (web/ 에서). 처음 한 번 npm ci
cd web && npm ci && npm run build && cd ..                # GitHub Pages용 → docs/report/
cd web && npm run build:single && cd ..                   # artifact용 틀 → web/dist-single/
python3 tools/report/single.py KR_8448036968              # artifact에 올릴 한 파일 → tools/report/KR_8448036968_single.html (아이콘은 16개씩 동시에 받아요)
python3 tools/report/fb_brief.py KR_8448036968            # 피드백 쓰기 전에 볼 한 장짜리 숫자 요약 (글자 출력)
bash tools/report/make_report.sh KR_8448036968            # 피드백까지 넣은 뒤 데이터+화면 빌드+한 파일 리포트를 한 번에
bash tools/report/prep.sh [KR_...]                        # 리포트 준비 한 번에: 데이터 + 피드백용 요약 + 필요한 규칙 장 출력, 화면 빌드는 뒤에서 미리 (11-22)
bash tools/report/finish.sh KR_...                        # 피드백을 쓴 뒤 마무리 한 번에: 검사, 한 파일 리포트, 글자/오류 확인, PC 저장용 사본
bash tools/report/finish.sh KR_... <<'EOF' {JSON} EOF     # 12-07: 피드백 JSON을 바로 넘기면 파일 쓰기까지 한 번에
python3 tools/report/autofill.py KR_...                  # 12-07: 룬, 소환사 주문, 아이템 완성 시각, 죽음 근거 중 빈 칸만 데이터로 채움(finish.sh가 불러요)
python tools/lite/pack.py [KR_...]                        # 12-07 경량 리포트: Claude에 붙여넣을 글 한 장(요약+규칙+형식)을 클립보드에. 자세한 건 tools/lite/README.md
python tools/lite/apply.py                               # 12-07 경량 리포트: 클립보드의 Claude 답(JSON)으로 검사, 저장, 리포트 만들기, 열기
python3 tools/report/report_data.py --lab KR_8448036968   # 실험 리포트 데이터 → tools/report/lab-data/ (저장소에 안 올림)
python3 tools/report/single.py KR_8448036968 --lab        # 실험 리포트 한 파일 → tools/report/KR_8448036968_lab_single.html (artifact로만 봐요)
python3 tools/report/single.py KR_8468231691 --draft      # 01~07 새 배치 시안(01, 02는 web/src/lab/Draft.jsx, 03~07은 DraftRest.jsx, 11-24) → tools/report/KR_8468231691_draft_single.html (artifact로만 봐요, 데이터는 본 리포트 그대로)

# 기준 데이터: 저장소 원본 경기로 뽑기 시험(키 필요 없음) / 쌓인 줄로 요약만 다시 만들기
python3 scripts/benchmarks.py test
python3 scripts/benchmarks.py summarize

# 기록 목록 시안
python3 tools/index/build_index.py . tools/report /tmp/index.html
```
- 리포트 주소: `https://tigid2.github.io/ranked-archive/report/?id=<경기ID>`. 화면은 열릴 때 `docs/report-data/<경기ID>.json`을 읽어요. 그래서 새 판이 들어와도 화면을 다시 빌드하지 않아요.
- 챔피언, 티어/LP는 `docs/data/games.json`에서 가져와요(예전처럼 환경 변수로 넣지 않아요).
- 피드백 파일이 없으면 숫자 리포트만 나와요(요약·체크리스트 칸은 "아직 없어요", 죽음은 모두 카드로).
- 아이콘은 데이터에 Data Dragon CDN 기준 경로(`img` 칸)로만 들어 있어요. 사이트는 CDN 주소를 붙이고, `single.py`는 미러에서 받아 파일 안에 넣어요(캐시는 `tools/report/img/`).
- 스킬 아이콘에 `data/dd_champ_<챔피언>.json`이 필요해요. 지금은 카이사, 자야만 있어요. 없으면 글자(QWER)만 나와요.
- 만들어진 한 파일 html, 아이콘 캐시, `web/node_modules`, `web/dist-single`은 저장소에 올리지 않아요(`.gitignore`). `docs/report/`(Pages용 빌드)는 올려요.

## 리플레이 1초 위치 (11-17)
- `raw/<경기ID>.pos.json.gz`가 있으면 `analyze.py`가 1분 위치 대신 써요: 죽을 때 주변 아군·적(그 순간), 합류한 적의 30초 전 자리, 오브젝트 30초 전 내 거리, 라인전 서폿 유무(1분 중 반 넘게 바텀). 없으면 예전 그대로예요. 분석 결과의 `positionSource`가 `replay`/`minute`.
- 형식: 슬롯 i = participantId i+1, `pos`는 [초, x, y]를 앞 값과의 차이로 적은 목록(푸는 법 `load_track`). `wards`는 와드 설치·끝남(아직 안 씀). `timing`은 게임 끝 → 리플레이 준비 → 받기 → 디코딩 → 올리기 시각.
- 올라오면 워크플로 "리포트 만들기"가 자동으로 돌아요.

## 워크플로
- "경기 기록 갱신": 경기를 받은 뒤 `report_data.py --all`까지 돌려서 새 판 리포트 데이터를 같이 저장해요.
- "리포트 만들기"(`report.yml`): `feedback/`, `web/`, `tools/report/`, `tools/analyze.py`, `benchmarks/*.json`을 올리면 자동으로 돌아요. 리포트 데이터와 화면을 다시 만들어 저장해요. 손으로도 실행할 수 있어요.

## React 화면 파일 (web/src/)
- `main.jsx` 데이터 읽기, `Report.jsx` 페이지 조립과 메뉴, `ui.jsx` 공통 조각(아이콘, 숫자 모양, 비교 막대)
- `sections/`: `Hero` / `Summary`(01) / `Flow`(02, 골드 차트 `GoldChart`) / `Lane`(03) / `Deaths`(04, 지도 `DeathMap`, 카드 `DeathCard`) / `Team`(05) / `Build`(06) / `Check`(07 체크리스트, 08 메모)

## report_data.py 함수 위치
- 아이콘 정보 `champ`, `item`, `spell`, `perk`, 본체 `build`(섹션별로 hero/flow/lane/deaths/team/build 칸을 만듦), 유불리 구간 `swings`, 죽을 때 스펠 `death_spells`, 분석 다시 돌리기 `run_analyze`

## build2.py (예전 생성기)
React 화면이 같은 결과를 내는 걸 확인했어요(11-08, 카이사·자야 판 스크린샷 비교). 지금은 `ds_build4.py`(디자인 시스템)가 이 파일을 불러 써서 남겨 뒀어요. 디자인 시스템을 다시 정할 때 같이 지워요.
예전 실행 방법: `RA_MID=… RA_CHAMP=… RA_TIER=… RA_LP=… RA_OUT=x.html python3 tools/report/build2.py local`

### build2.py 함수 위치 (grep으로 찾기)
- 아이콘/이름: `asset`, `gray_map`, `cimg`
- 계산: `pf`, `purchases`, 오브젝트 정리 `merge_grubs`
- 히어로 `hero` / 01 요약 `sec_summary`
- 02 흐름: `gold_chart`, `swings`, `focus_stats`, `flow_extra`, `sec_flow`
- 03 라인전: `sup_block`, `bot_kills_fact`, `sec_lane`
- 04 죽음: `death_map`, `death_spells`, `sec_deaths`
- 05 팀 `sec_team` / 06 빌드 `item_timeline`, `sec_build` / 07 체크리스트 `sec_check` / 08 메모 `sec_memo`
- 페이지 조립 `page`, 글꼴 넣기 `embed`

`analyze.py`: 본체 `analyze`, 라인전 서폿/바텀 원딜 킬 `lane_support`, 기준 데이터 대비 `vs_benchmark`(결과의 `benchmark` 칸)

`scripts/benchmarks.py`: 한 판에서 숫자 뽑기 `extract_row`, 요약 `summarize`, 수집 `collect`/`find_games`, 요청 속도 `Limiter`

## 알아 둘 것
- 기준 데이터의 이 판 숫자는 `analyze.py`가 `scripts/benchmarks.py`의 `extract_row`를 그대로 불러서 계산해요. 계산 방법을 바꿀 때는 `extract_row` 한 곳만 고치고 `summarize`로 요약을 다시 만들어요.
- 기준 데이터의 티어는 "판을 찾은 참가자"의 티어예요. 그 판의 원딜 티어를 따로 확인하지는 않아요(요청 수를 아끼려고).
- 자야 판 게임 중 기록은 PC에서 직접 가져와서 `raw/KR_8448036968.live.json`에 있어요(`live/`에 두면 갱신 워크플로가 지워요). 28:45 죽음은 골드 1,465와 체력 흐름(67% → 2%), 23:53 죽음은 골드 1,925만 있어요.
- 카이사 판도 서폿 칸이 나와요(서폿 있을 때 CS 51 : 72, 없을 때 34 : 25, 바텀 원딜 킬 2 : 3). 카이사 피드백 글은 이 규칙으로 아직 다시 보지 않았어요.
- `analyze.py` 버그: 역할 퀘스트 신발의 완성 시간이 틀려요.
- **미니맵 기록(11-08 추가, 실제 게임에서는 아직 안 돌려 봄)**
  - 기록 프로그램: `MinimapTracker`. 롤 창 오른쪽 아래 정사각형(창 높이의 절반, 너비의 40% 중 작은 쪽)을 1초에 한 번 읽어요. 챔피언 아이콘은 Data Dragon 그림의 가운데 60%를 써요(테두리 색을 피하려고).
  - 아이콘 크기는 게임 60초 뒤부터 우리 팀 아이콘으로 맞추고, 창 크기별로 `cache/minimap.json`에 저장해요. 흑백으로 두 후보를 찾고 그 자리만 컬러로 다시 비교해요(가짜 화면에서 한 번 49ms).
  - 기록: 게임 기록의 `minimap.frames` = `[게임 시간, [[선수 번호, x, y, 점수], ...]]`. 점수 40 이상만 남겨요. 죽음마다 `minimap` = 죽기 직전 회색 미니맵과 가장 밝았던 밝기(96×96, zlib+base64).
  - 확인용 그림: PC `debug/`의 `minimap_calib_*.png`(크기 맞춘 때), `minimap_death_*.png`(죽기 직전). 파랑 우리 팀, 빨강 상대, 노랑 나.
  - 분석: `analyze.py`의 `minimap_view`. 미니맵 위치를 따로 모르니 Riot 1분 위치와 맞춰서 맵 좌표로 바꿔요(점수 80 이상 아이콘으로 직선 맞추기). 보였다고 보는 기준은 점수 60 이상 + 1분 기록 근처 위치 확인 + 2.5초 안에 가까운 자리에서 다시 찾힘. 결과는 `minimap`(맞추기 품질)과 죽음마다 `minimap`(죽인 적이 몇 초 전부터 보였는지 `seenFor`, 적 정글 마지막으로 보인 때·자리, 내 시야 바로 바깥 안개 비율 `fog.share`).
  - 11-16부터 아이콘 찾는 방법이 바뀌었어요(기록 `version: 2`): 색 테두리 원을 먼저 찾고, 겹친 아이콘은 안 가려진 부분만 비교해요. 받아들인 아이콘만 기록하고 점수는 60 이상이에요. 번호 -1/-2는 이름 모르는 상대/우리 팀 아이콘이에요. 확인용 그림은 표시 없는 `*_raw.png`와 표시한 그림 두 장씩, `minimap_sample_*`은 3분마다 저장해요. 자세한 내용과 시험 결과는 `notes/plan-2026-11.md`.
  - 11-16 추가(함부로 추정하지 않기): 바로 전 위치로 이어 붙인 자리는 점수 55(추정)로 적어서 "보였다"(60)에 들어가지 않아요. 추정 자리는 다음 추정의 출발점으로 쓰지 않아요. 아이콘이 겹친 걸 보면 10초 동안 1초에 3번 읽어요(`minimap_fight_checks_per_second`).
  - 죽음마다 적의 `status`: `seen`(보였음) / `notSeen`(안 보였음) / `unknown`(판단 안 함, 이유는 `why`). 예전 방식 기록(version 1), 죽기 전 5초에 읽은 횟수가 3번 미만, 내 근처에 이름 모르는 상대 아이콘이나 추정 자리가 있으면 `unknown`이에요. 리포트와 자동 진단은 `notSeen`만 "안 보였음"으로 써야 해요.
  - 설정: `config.json`의 `minimap_check`(끄기), `minimap_checks_per_second`, `minimap_side`(미니맵을 왼쪽에 두면 "left").
- `ds_build4.py`는 아직 v1 디자인 기준이라 지금 `report.css`(v4)로 돌리면 "색 빠짐"으로 멈춰요. 디자인 시스템을 v4로 갱신할 때 같이 고쳐요.
