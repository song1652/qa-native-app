# QA Automation — Native App 작업 가이드

이 저장소는 웹 QA 프로젝트와 분리된 Appium 기반 Android/iOS 네이티브 앱 자동화 프로젝트입니다.

## TC 스튜디오

- 승인된 TC의 테스트 코드를 작성·완성하거나 힐링하기 전에 [Android/iOS Appium 구현·힐링 스킬](.claude/skills/app-tc-implementation/SKILL.md)과 해당 원본 TC를 읽고 적용한다.

- TC 작성·재작성 시 [테스트 설계 기법 적용 기준](docs/guides/TC_DESIGN_RULES.md)을 읽고 요구사항에 해당하는 기법만 적용한다.

- 현재 사용법과 화면: [`docs/guides/USER_GUIDE.html`](docs/guides/USER_GUIDE.html). 완료된 개발 계획·PRD·디자인 문서는 사용자 요청으로 정리했습니다.
- TC 스튜디오는 웹 저장소(`/Users/junghoyoung/qa-native-fixed`, 기준 `f4e7a6b`)를 **참고만 해서 이 저장소에 이식**한다. 웹 저장소는 읽기 전용 — 수정·커밋·push·서버 재시작 금지.
- 대시보드 `http://localhost:8767`의 TC 스튜디오 메뉴는 웹 원본과 같은 독립 화면 `/tc-studio`로 이동한다. 여기에서 엑셀 TC 가져오기, 기획 자료 기반 초안 생성, 검토, 엑셀·Markdown 내보내기를 수행한다. API는 `agents/dashboard/routes/tc_studio.py`, 데이터 처리는 `scripts/_tc_*.py`, 저장소는 `state/tc_library/`다.
- 앱 스위트의 Android/iOS 결과는 `results`에 따로 저장한다. Markdown은 `scripts/_tc_md_export.py`가 기존 `scripts/import_excel.py:_render_markdown` 형식으로 만들어 `testcases/{android,ios}/{group}/`에 쓴다.
- 엑셀 가져오기는 TC 스튜디오에 통합되어 있다. 예전 `/?view=import` 주소는 서버가 `/tc-studio?import=1`(가져오기 모달)로 보낸다. 테스트에서는 `state/tc_library/`, `testcases/`, `import/`의 실제 데이터를 사용하지 않는다.
- 초안 생성은 `claude -p` CLI를 subprocess로 호출한다(`scripts/_tc_generate.py`). 대시보드를 띄운 계정에서 `claude`가 설치·로그인되어 있어야 한다. 환경 변수: `TCS_CLAUDE_MODEL`(예: `claude-opus-5-5`, 비우면 CLI 기본 모델), `TCS_CLAUDE_BIN`(claude 실행 파일 경로), `TCS_CHUNK_TIMEOUT`(섹션당 제한 초, 기본 300).

## 대시보드 디자인과 서버

- 대시보드와 TC 스튜디오는 밝은 테마를 기준으로 유지합니다. 어두운 테마로 되돌리지 않습니다.
- 실제 앱 서버는 이 저장소의 `main`에서 `.venv/bin/python agents/dashboard/serve.py`로 실행합니다 (포트 8767). 목업 서버와 구분합니다.
- 공통 상단에는 파란 문서 체크 SVG 아이콘을 사용하고, 파이프라인 실행은 해당 화면 안의 버튼으로 제공합니다.

## 협업 방식

- 사용자 요청에서 서로 독립적인 작업은 병렬 에이전트로 나눠 진행합니다. 같은 파일을 동시에 수정하거나 순서가 필요한 작업은 조율합니다.

## 핵심 원칙

- 외부 LLM SDK(`anthropic`, `langchain`, `openai` 등)를 제품 코드에 import하지 않습니다.
- 파이프라인 단계 결과는 `state/pipeline.json`에 기록합니다.
- 테스트 함수명은 `test_{english_snake_case}`를 사용합니다.
- 생성 테스트 파일은 드라이버 초기화까지 포함하는 자체 완결 형태를 유지합니다.
- locator의 기준값은 `config/locators.json`에서 관리합니다. 생성된 `.py` 파일은 산출물입니다.
- Android와 iOS UI hierarchy snapshot은 동일한 화면명 아래에서도 플랫폼별로 분리합니다.

## 파이프라인

```text
01_analyze → 02_generate → 03_lint → 05_execute → 06_heal
```

- `01_analyze.py`: Appium native hierarchy와 감지된 WebView DOM을 분리 수집
- `02_generate.py`: native 우선·선택적 Playwright WebView pytest 생성
- `03_lint.py`: 생성 코드 flake8 검사
- `05_execute.py`: pytest/Appium 실행 및 리포트 저장. 실패한 테스트의 무조건 재실행을 막기 위해 `rerunfailures` 플러그인을 비활성화합니다. 연결 확인 조회만 제한된 횟수로 재시도합니다.
- `06_heal.py`: 실패 직전 최신 hierarchy를 다시 수집하고 유일 후보만 healing

대시보드의 전체 실행은 위 순서의 단일 파이프라인입니다. 제품에는 단일/병렬 실행 유형을 별도로 노출하지 않습니다.

플랫폼별 TC 입력과 생성 코드는 다음 경로를 사용합니다.

```text
testcases/android/{group}/ → tests/generated/android/{group}/
testcases/ios/{group}/     → tests/generated/ios/{group}/
```

대시보드에서 Android를 선택하면 `testcases/android`만, iOS를 선택하면 `testcases/ios`만 실행 대상으로 노출합니다. 플랫폼 루트는 생성 결과에 다시 중첩하지 않습니다.

## TC Markdown 형식 (`scripts/import_excel.py`)

`import_excel._render_markdown`이 `02_generate.parse_tc_blocks`가 읽는 `## 테스트 케이스 N` 블록 형식을 만드는 **유일한** 함수입니다. TC 스튜디오 Markdown 내보내기(`scripts/_tc_md_export.py`)가 이 함수를 씁니다. 형식을 바꾸면 `tests/unit/test_generate_markdown_parsing.py`로 왕복을 확인합니다.

## 실행·복구 정합성 정책

- 대시보드 실행은 논리 작업 단위로 하나만 허용합니다. 폴더 사이 대기·healing 중에도 예약을 유지하며 Capture 세션과 동시에 실행하지 않습니다.
- 취소/리셋은 프로세스 그룹 종료를 확인해야 예약을 해제합니다. 취소 후 다음 단계·healing·재실행을 시작하지 않습니다.
- 분석·healing·검증에는 선택한 DEVICE_MODE/DEVICE_UDID 및 QA_RUN_ID를 전달합니다. 다른 기기로 fallback하지 않습니다.
- 실행 결과는 `state/runs/{run_id}/execution_result.json`, pytest 중간 결과는 같은 run 아래 호출별 디렉터리에 저장합니다. `pipeline.json`은 최신 상태 호환용이며 과거 실행 결과 조회에 사용하지 않습니다.
- 복구 검증 실패/예외 시 이번 시도 직전 코드와 Locator 레지스트리를 복원합니다. 기존 `.backup`을 원복 기준으로 사용하지 않습니다.

## 재시작·시간 초과 대응 정책

- 실행 예약·로그/run ID·배치·프로세스 시작 정보를 원자적으로 저장합니다. 재시작 후 PID 소유권을 검증하고 살아 있는 실행을 추적하며, 남은 단계나 앱 동작을 자동 재생하지 않습니다.
- 단계 제한 시간은 `QA_STAGE_TIMEOUT_SECONDS`(기본 1800초, 유한한 양수)입니다. 시간 초과 시 프로세스 그룹 종료를 확인하고 `timed_out`을 기록합니다. 확인되지 않은 프로세스는 임의로 종료하거나 실행 차단을 해제하지 않습니다.
- `execution_result.json`의 실행별 상태를 우선하여 실행 기록을 병합합니다. 불완전한 manifest의 일부 통과 결과로 전체 실행을 통과 처리하지 않습니다.
- Capture 연결은 Android 120초/iOS 400초 제한, iOS 클라이언트는 420초 여유를 유지합니다. 늦게 완료된 드라이버를 새 세션에 붙이지 않으며 연결 정리 중에는 충돌하는 실행을 막습니다.
- Capture 세션 JSON은 원자적 교체로 저장합니다. 무선 ADB 재연결은 활성 Capture와 같은 주소에만 허용하고 실제 `get-state`를 검증합니다.

## 오류별 대응·알림 정책

- 연결 상태·화면·hierarchy처럼 읽기만 하는 요청에 한해 알려진 일시적 통신 오류를 제한된 횟수로 재시도합니다. 세션 생성·탭·입력·스크롤·뒤로가기를 자동 재전송하지 않습니다.
- 실행 실패는 공통 오류 분류와 고정된 사용자 대응 문구를 저장합니다. Locator 실패만 기존 자동 healing 대상이며, 검증·환경 오류와 섞이면 자동 복구를 중단합니다. 원인 불명 오류를 Locator 오류로 추측하지 않습니다. 최신 분석에서 실제 수집한 화면만 복구에 사용하며, 수집·복구 검증 실패 시 변경을 되돌리고 추가 자동 실행을 중단합니다.
- `/api/recovery-notices`는 실행별 결과·Capture 연결 상태에서 알림을 읽습니다. 알림은 제품 안에 표시하며 원시 traceback·인증 URL을 안내 문구에 노출하지 않습니다. 확인 상태는 브라우저별이며 실행 결과를 삭제하지 않습니다.

## 화면 캡처로 작성 (Capture)

대시보드의 **화면 캡처로 작성** 메뉴(`/?view=capture`)에서 실제 앱 화면을 보며 요소를 선택하고 TC를 직접 생성합니다.

**구성 요소:**
- FastAPI 세션 API, 플랫폼별 세션 충돌 방지, Android MJPEG/iOS polling 화면, 세션 설정 화면
- hierarchy 트리 렌더링·노드 선택, 동작 기록(tap/scroll/back/wait), Locator 후보·승인
- `저장 및 생성` 버튼 → `/capture/generate_from_actions` → 자체 완결형 pytest 파일 생성
- 생성 코드 구조: `_build_driver()` + `_el()` + `_ios_tap()` (iOS 전용) + class + test 함수
- Healing 연계: 실패 TC에서 Locator 검토 단계 재진입
- **iOS 화면 미러링**: XCUITest + `GET /capture/screenshot` polling (1.2초), 25회 실패 후 에러 표시 (WDA 안정화 30초 여유)
- **화면 전환 자동 감지**: `GET /capture/page_source_hash` 4초 폴링 → hash 변경 시 hierarchy 자동 새로고침 (쿨다운 3초)
- **back 액션**: 실행 후 1.2초 뒤 hierarchy 자동 새로고침
- **세션 복구**: mirror 에러 시 "세션 재연결" 버튼 → `csReLaunch()` → Back 없이 드라이버 재시작
- **Nova MCP** (`routes/mcp.py`): HTTP+SSE MCP 서버, JSON-RPC 2.0, 툴 9종. Claude Code에서 MCP 툴 호출 시 자동 연결, 대시보드 MCP ON/OFF 칩으로 상태 확인·수동 해제
- **TC 생성 소스 필터**: `/capture/generate_from_actions`에 `source_filter` 파라미터 추가 (`all`|`user`|`mcp`, 기본 `all`). `screenshot`·`hierarchy` 등 비실행 타입은 자동 제거. 생성 TC docstring에 출처(user/mcp/mixed)·액션 수 표기
- **Livetail**: Livetail 버튼이 캡처 세션 없이도 항상 표시. 페이지 로드 시 WebSocket 자동 연결
- **파이프라인 Livetail 연동**: `pipeline.py`의 각 단계 시작·완료가 Livetail에 `source: pipeline` 이벤트로 실시간 표시 (단건 `/api/run` 포함)

**TC 파일 명명 규칙:**
- `tc_group` → 폴더명: `tests/generated/{platform}/{tc_group}/`
- `tc_id` → 파일명: `{tc_id}.py` (같은 그룹에 여러 TC 누적 가능)
- 예: group=`settings`, id=`tc_settings_v1` → `tests/generated/android/settings/tc_settings_v1.py`
- `pytest tests/generated/android/settings/` 한 번에 그룹 전체 실행

**Locator 생성 규칙:**
- Android: app-specific `resource-id` > `content-desc` > `text` > generic-id(android:id/*) > class
- iOS: `label`(사람이 읽는 텍스트) > `name`(bundle ID 스타일) > predicate > xpath
- iOS accessibility-id tap → `_ios_tap(label)` 헬퍼 생성: `find_element` 실패 시 `mobile: scroll` 자동 스크롤 후 탭

**제약 및 주의사항:**
- Android: MJPEG 스트리밍은 포트 8093, Appium 서버에 `--allow-insecure=uiautomator2:adb_screen_streaming` 플래그 필요 (Appium 3.x)
- iOS: XCUITest 세션에는 `bundle_id`와 `device_name`(Simulator 이름)이 필요합니다. `xcrun simctl list`로 정확한 이름 확인
- **iOS XCUITest 세션 충돌**: 시뮬레이터당 세션 1개만 허용. iOS 캡처 세션이 열려 있으면 iOS pytest TC를 동시에 실행할 수 없음 (반대도 동일). 충돌 시 드라이버가 None이 되며 "세션 재연결" 버튼으로 복구
- **플랫폼별 독립 가드**: iOS 캡처 세션이 열려 있어도 Android 파이프라인 실행 가능 (반대도 동일). 같은 플랫폼에서만 세션이 충돌합니다
- Android 세션 key는 `app_package` / `app_activity`, iOS는 `bundle_id`를 사용합니다

## Locator 작업 규칙

1. Appium Inspector 또는 native hierarchy에서 요소 속성을 확인합니다.
2. 확인한 플랫폼별 locator를 `config/locators.json`에 저장합니다.
3. strict 생성으로 registry 누락을 차단합니다.
4. 실패 시 `06_heal.py`가 locator surface에 따라 native XML 또는 WebView DOM에서 후보를 찾습니다.
5. 후보가 유일하고 신뢰도가 높을 때만 registry를 갱신합니다.
6. 후보가 모호하거나 snapshot이 없으면 자동 변경하지 않고 실패 상태로 남깁니다.

```bash
python scripts/02_generate.py --platform android --strict-locators
python scripts/02_generate.py --platform ios --strict-locators
```

현재 healing 동작은 `scripts/06_heal.py`와 위 locator 규칙을 기준으로 확인합니다.

## 설정 파일

| 파일 | 역할 |
|---|---|
| `config/test_data.json` | 앱 package/activity, bundle ID, 테스트 데이터 |
| `config/devices.json` | Android/iOS capability. **스키마 (v0.6 확정)**: 모든 모드 키는 **단수형 배열** — `android.emulator[]`, `android.real_device[]`, `ios.simulator[]`, `ios.real_device[]`. 각 항목에 `default: true`로 기본 디바이스 지정. **케이스 규칙**: Appium에 직접 전달되는 필드는 camelCase(`deviceName`, `mjpegServerPort` 등), 대시보드 전용 필드는 snake_case(`default`, `wifi_ip`, `team_id`). 대시보드 **환경 설정**에서 관리 — 직접 편집 시 배열 형식·케이스 규칙 유지 필수. **MJPEG caps**는 각 emulator 항목 안에 flat하게 포함 (`mjpegServerPort`, `mjpegScalingFactor`, `mjpegServerScreenshotQuality`). **Android 실기기 식별자**: `android.real_device[]` 항목에서 adb serial은 `udid` 키에 저장하고, `/api/env/status` 응답에서는 `serial`로 노출됨 — `config/devices.json` 직접 편집 시 `udid` 키 사용 필수. |
| `config/screens.json` | 분석 화면과 진입 action |
| `config/locators.json` | 플랫폼별 target locator registry |
| `config/jira_config.json` | 이 제품 전용 Jira 프로젝트/이슈 설정 |
| `config/observability.json` | TC 실행 관측성 옵션. 파일이 없으면 코드 기본값 적용 |

`config/locators.json` target key는 `{tc_slug}.{selector_key}` 형식입니다. entry의 `surface`는 `auto`(native 우선), `native`, `webview` 중 하나이며 WebView locator는 `webview` 객체에 별도로 둡니다. WebView가 감지되지 않으면 Playwright를 시작하지 않으며, CDP 미지원 WebView는 Appium context로 실행합니다.

대시보드 전체 실행이 Locator 오류로 허용된 자동 복구·후속 실행을 최대 3회 진행한 뒤에도 실패하면 `scripts/jira_reporter.py`가 이 프로젝트의 Jira 설정으로 Bug를 생성하고 스크린샷/영상을 첨부합니다. `JIRA_TOKEN`이 없으면 Jira 보고만 건너뛰며 테스트 결과는 유지합니다. Jira 설정은 다른 제품과 공유하지 않습니다.

## 실행 명령

```bash
appium --address 127.0.0.1 --port 4723
.venv/bin/python agents/dashboard/serve.py   # 포트 8767

# 아래 스크립트는 .venv 활성화 상태에서 실행 (source .venv/bin/activate)
# Android
python scripts/01_analyze.py --platform android --mode emulator
python scripts/02_generate.py --platform android --strict-locators
python scripts/03_lint.py --platform android
python scripts/05_execute.py --platform android

# iOS
python scripts/01_analyze.py --platform ios --mode simulator
python scripts/02_generate.py --platform ios --strict-locators
python scripts/03_lint.py --platform ios
python scripts/05_execute.py --platform ios
```

## 디렉토리 규칙

```text
config/locators.json       # locator source of truth
config/{devices,screens,test_data}.json
scripts/                   # 분석·생성·린트·실행·힐링
import/                    # export_testcases_excel.py 출력 (Markdown → Excel)
testcases/{android,ios}/   # OS별 입력 TC Markdown
tests/generated/{android,ios}/ # OS별 생성 코드
tests/reports/             # 실행 리포트
state/pipeline.json        # 실행 상태와 snapshot
state/capture_session.json # 화면 캡처 세션 상태
state/tc_library/          # TC 스튜디오 라이브러리·작업·이력
state/runs/{run_id}/artifacts/ # TC attempt별 영상·시스템 로그 + manifest.json
logs/                      # 단계별 로그
docs/guides/USER_GUIDE.html # 현재 사용자 가이드
docs/images/              # 현재 화면·상태별 설명 이미지
```

## 변경 시 검증

```bash
python3 -m py_compile scripts/*.py
python3 scripts/02_generate.py --platform android --strict-locators
python3 scripts/02_generate.py --platform ios --strict-locators
git diff --check
```

오류별 정책은 `scripts/error_policy.py`를 기준으로 확인합니다. pytest 호출에 `-p no:rerunfailures`가 포함되어 실패한 앱 동작을 무조건 반복하지 않는지 확인합니다.

실제 Appium 실행은 연결된 서버와 디바이스가 있을 때 별도로 수행합니다.

## 환경 설정

대시보드 **환경 설정** 메뉴(`/?view=config`)에서 Appium 서버와 디바이스(에뮬레이터/시뮬레이터/실기기)를 관리합니다.

환경 설정 사용법은 [현재 사용자 가이드](docs/guides/USER_GUIDE.html)를 확인합니다. 완료된 마이그레이션 계획을 다시 실행하지 않습니다.

**Appium 5값 상태 모델**: `stopped` / `starting` / `managed` / `external` / `error`  
`error` 상태는 자동 해소 없음 — 사용자가 "다시 시도" 클릭 또는 명시적 액션 시에만 전이.

**Appium 바인딩**: `--address 127.0.0.1` 고정. Appium은 인증 없이 앱 설치·파일 전송·셸 실행 권한을 노출하므로 `0.0.0.0` 바인딩을 금지합니다. 원격 디바이스 팜이 필요하면 인증·TLS를 포함한 별도 설계로 다룹니다.

**에뮬레이터/시뮬레이터는 Appium과 독립적으로 시작합니다.** Appium이 `stopped`/`error` 상태여도 AVD 시작·시뮬레이터 부팅이 가능합니다. Appium은 **캡처 세션 시작과 파이프라인 실행**의 선행 조건일 뿐이며, 디바이스 컨트롤에 잠금(`locked`) 상태를 표시하지 않습니다.

**Capture 가드는 플랫폼별로 분리됩니다**: `is_capture_active(platform: str | None = None)` (`agents/dashboard/utils/state.py`). 인자를 생략하면 플랫폼 무관 전체 확인이고, `"android"` / `"ios"`를 넘기면 해당 플랫폼 세션만 확인합니다. `state/capture_session.json`에 `platform` 필드가 없는 구버전 레코드는 보수적으로 `True`(차단)를 반환합니다. 무인자 기존 호출부는 하위호환으로 그대로 동작합니다.

**API 가드 정책**:
- `POST /api/env/appium/stop`: `is_capture_active()` (플랫폼 무관 전체) 활성 시 `403 capture_session_active`, 파이프라인 실행 중 `409 pipeline_running`. **`external` 상태에서도 중지 가능** — `lsof -ti :<port>`로 PID 탐색 후 SIGTERM (v1.0)
- `POST /api/env/android/avd/stop`: `is_capture_active("android")` 활성 시 `403 capture_session_active` — iOS Capture 세션은 차단 사유가 아님
- `POST /api/env/ios/simulator/stop`: `is_capture_active("ios")` 활성 시 `403 capture_session_active` — Android Capture 세션은 차단 사유가 아님
- `POST /api/env/android/avd/start`: `is_capture_active("android")` 활성 시 `403`, 다른 에뮬레이터 실행 중 `409 already_running`. **Appium 상태 가드 없음**
- `POST /api/env/ios/simulator/start`: `is_capture_active("ios")` 활성 시 `403`. **Appium 상태 가드 없음**. 생략 시 `devices.json`의 `default: true` 시뮬레이터를 사용. `subprocess.Popen`(비동기)으로 즉시 202 + `status: "starting"` 반환 — 3초 폴링이 `simctl list` Booted 감지 시 `running` 전환 (v1.0)
- Android 실기기 `real/connect`·`real/disconnect`·`real/pair`는 `is_capture_active("android")`, iOS `real/wda_build`는 `is_capture_active("ios")` 활성 시 `403 capture_session_active`

**디바이스 추가/삭제**: `POST /api/env/{android,ios}/{add,remove}` 4종이 구현되어 있으며, 모든 `devices.json` 쓰기는 `agents/dashboard/utils/state.py`의 `save_devices_json()`을 경유합니다 (`.json.tmp` 기록 → `Path.replace()` 원자적 교체, `default` 중복 시 `ValueError` → 400). `config/devices.json`에 직접 `write_text()`하는 경로를 새로 만들지 마세요.

- 요청 스키마: `add` = `{mode, deviceName, avd?|udid?, default?}`, `remove` = `{mode, deviceName}`. `mode`는 Android `emulator|real_device`, iOS `simulator|real_device`
- 마지막 1개 항목은 삭제 불가 (`400 last_device`). `default: true` 항목 삭제 시 남은 첫 항목이 승계
- 대시보드 환경 설정에 추가 버튼·모달·삭제 UI가 구현되어 있습니다
- add·remove에 Capture/파이프라인 **잠금 가드가 구현**되어 있습니다. 세션 활성 중 호출 시 403이 반환됩니다

`is_capture_active(platform: str | None = None)` — 인자를 생략하면 전체 플랫폼을 확인합니다(기존 무인자 호출부와 하위호환). 세션 레코드에서 플랫폼을 식별할 수 없으면 보수적으로 `True`를 반환합니다.

## Capture 실행 대상 정책

- 선택된 `target` 종류를 강제합니다. 에뮬레이터/시뮬레이터가 준비되지 않으면 실패 안내를 반환하며 실기기로 자동 대체하지 않습니다.
- Appium과 ADB에 기기 선택을 맡기지 않습니다. 실제 연결 상태와 대상 종류를 검증한 정확한 UDID/serial을 명시합니다.
- 실행·미러링·조작·재연결은 세션의 동일한 기기 ID를 사용합니다. 다른 종류의 기기에 기존 세션을 재사용하지 않습니다.
- 플랫폼·대상을 바꾸면 환경 확인을 다시 진행합니다. 사용자가 환경 설정에서 기기를 시작하거나 대상을 명시적으로 변경하게 안내합니다.

## TC 실행 관측성

`tests/generated/` TC 실행 시 attempt 단위 화면 영상과 시스템 로그를 수집합니다.

- 저장: `state/runs/{run_id}/artifacts/{node_slug}/attempt{n}/`
- 기본 보존: `on_failure`; 대시보드에서 `always` 선택 가능
- 조회: 대시보드 증거 패널 또는 `GET /api/run_artifacts/{run_id}`
- 보존 상한: 최근 20 run 및 총 2GB
- Locator 자동 복구 검증과 성공한 복구 후 실행은 최초 run_id 아래 시도로 누적합니다. pytest의 일괄 실패 반복은 비활성화합니다.
- `QA_OBS_DISABLE=1` 또는 `QA_OBS_KEEP=never`이면 수집 프로세스를 시작하지 않음
- iOS 실기기는 M1에서 미지원

## 연속 Appium 세션 주의사항

여러 테스트의 순차 실행 중 UiAutomator2 초기화 실패가 발생하면 이전 세션 정리와 선택 기기·Appium 상태를 확인합니다. 세션 오류는 Locator 복구 대상이 아니며 테스트를 자동 반복하지 않습니다. `scripts/error_policy.py`의 대응 안내와 `agents/lessons_learned.md`를 참고하고, 환경 복구와 기존 실행 종료가 확인된 뒤 사용자가 다시 실행합니다.

## 대시보드 서버 재시작 시 프로세스 복구

대시보드 서버(`serve.py`) 재시작 시 `state/running_procs.json`의 실행 예약·로그·실행 ID와 PID·시작 시각·명령을 확인합니다. 소유권이 확인된 살아 있는 실행을 복원하고 종료된 실행은 저장 결과와 대조합니다. 남은 단계나 기기 조작은 자동 재개하지 않습니다.

- 복원된 실행도 취소 후 프로세스 그룹 종료가 확인되어야 새 실행을 허용합니다.
- 로그 조회는 실행별 결과를 연결하며 복원할 수 없는 작업을 중단·미완료로 구분합니다.
- 실행 예약을 복원하므로 재시작 전 작업과 새 작업의 충돌을 막습니다.

대시보드 WebSocket(Livetail)이 서버 재시작으로 끊기면 지수 백오프(1초→2초→…→30초)로 자동 재연결합니다. 재연결 후 이후 이벤트부터 정상 수신됩니다.

`state/running_procs.json`은 `_running`의 살아있는 PID 스냅샷입니다. 직접 편집하지 마세요. 프로세스가 정상 종료되면 자동으로 제거됩니다.
