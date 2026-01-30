# RealitySync Debugger

> **Human-in-the-Loop 웹 디버깅 도구**
>
> Claude Code가 실제 사용자 경험을 분석할 수 있는 풀스택 웹 디버깅 도구입니다.

## 개요

웹 서비스를 개발할 때, 코드가 "완벽하게 구현되었다"고 생각해도 실제 사용자가 사용하면 버그가 많고 엉뚱하게 작동하는 경우가 많습니다. RealitySync Debugger는 이 문제를 해결하기 위해 설계되었습니다.

**핵심 아이디어:** 사용자가 웹 서비스를 사용하는 모습을 영상으로 녹화하면서, 동시에 클릭 타이밍, 위치, 콘솔 로그, 네트워크 요청, WebSocket 메시지 등을 촘촘하게 기록합니다. 이 데이터를 Claude Code가 분석하여 정확한 디버깅을 수행할 수 있습니다.

## 기능

### 1. 화면 녹화 (30 FPS)
- Playwright 기반 고품질 비디오 녹화
- Playwright 트레이스 파일 (trace.playwright.dev에서 시각적 디버깅)

### 2. 사용자 입력 로깅
- 클릭 위치 + **타겟 요소 CSS 셀렉터**
- 키보드 입력 (비밀번호 필드는 자동 마스킹)
- 스크롤 이벤트

### 3. 브라우저 콘솔 캡처
- log, warn, error 레벨별 분류
- 스택 트레이스 포함
- 에러 발생 시 자동 스크린샷

### 4. 네트워크 요청/응답
- 전체 HTTP 요청/응답 헤더, 바디
- 요청 소요 시간 측정
- 실패한 요청 자동 표시

### 5. WebSocket 메시지
- 모든 송수신 메시지 캡처
- 연결/해제 이벤트 기록

### 6. AI 친화적 출력
- `manifest.json`: Claude Code가 먼저 읽어야 할 세션 개요
- `timeline.json`: 모든 이벤트의 시간순 통합 뷰
- `report.md`: 사람이 읽기 쉬운 요약 보고서

## 설치

```bash
# 1. 의존성 설치
pip install -r requirements.txt

# 2. Playwright 브라우저 설치
playwright install chromium
```

## 사용법

### 1. 디버깅 세션 캡처

```bash
# 기본 사용법
python -m realitysync capture http://localhost:5173

# 옵션 지정
python -m realitysync capture http://localhost:5173 \
  --duration 120 \      # 최대 녹화 시간 (초)
  --browser chromium \  # 브라우저 선택
  --width 1920 \        # 화면 너비
  --height 1080 \       # 화면 높이
  --fps 30              # 프레임 레이트
```

### 2. 세션 목록 확인

```bash
python -m realitysync list
```

### 3. 오래된 세션 정리

```bash
# 7일 이상 된 세션 삭제
python -m realitysync clean --older-than 7d

# 최근 5개만 유지
python -m realitysync clean --keep 5

# 모든 세션 삭제
python -m realitysync clean --all -y
```

### 4. 세션 상세 보기

```bash
# 최근 세션
python -m realitysync show

# 특정 세션
python -m realitysync show 20260129_143052
```

## Claude Code와 협업하기

### Step 1: 버그 재현

```bash
python -m realitysync capture http://localhost:5173 --duration 60
```

1. 브라우저가 자동으로 열립니다
2. 버그가 발생하는 동작을 수행합니다
3. **ESC 키**를 눌러 종료합니다

### Step 2: Claude Code에게 분석 요청

```
현재 프로젝트의 .debug_sessions/20260129_143052 폴더를 분석해줘.
manifest.json을 읽고, 에러와 실패한 요청을 확인해서
코드의 어떤 부분에 문제가 있는지 찾아줘.
```

### Step 3: 수정 및 검증

Claude Code가 제안한 수정을 적용하고, 새 디버깅 세션으로 검증합니다.

## 출력 파일 구조

```
.debug_sessions/20260129_143052/
├── manifest.json       # Claude Code가 먼저 읽어야 할 파일
├── video/
│   └── session.webm   # 화면 녹화
├── trace.zip          # Playwright 트레이스
├── events.json        # 사용자 입력 로그
├── console.json       # 브라우저 콘솔 로그
├── network.json       # HTTP 요청/응답
├── websocket.json     # WebSocket 메시지
├── timeline.json      # 통합 타임라인
├── screenshots/       # 에러 시점 스크린샷
└── report.md          # 요약 보고서
```

## 데이터 스키마

### events.json (사용자 입력)

```json
{
  "events": [
    {
      "id": "click_0001",
      "type": "click",
      "timestamp_ms": 1500.5,
      "video_frame": 45,
      "x": 450,
      "y": 300,
      "button": "left",
      "target": {
        "selector": "button.submit-btn",
        "tag": "BUTTON",
        "text": "Submit",
        "id": "submit-button"
      }
    }
  ]
}
```

### timeline.json (통합 타임라인)

```json
{
  "entries": [
    {
      "timestamp_ms": 1500.5,
      "video_frame": 45,
      "source": "event",
      "event_type": "click",
      "event_id": "click_0001",
      "summary": "Click (450, 300) on button.submit-btn",
      "severity": "info"
    },
    {
      "timestamp_ms": 1550.2,
      "video_frame": 46,
      "source": "console",
      "event_type": "error",
      "event_id": "log_0003",
      "summary": "[ERROR] Uncaught TypeError: Cannot read property...",
      "severity": "error"
    }
  ]
}
```

## 타임스탬프 동기화

모든 이벤트는 세션 시작 시점(0ms)부터의 경과 시간으로 기록됩니다.

- `timestamp_ms`: 밀리초 단위 경과 시간
- `video_frame`: 해당 시점의 비디오 프레임 번호

**프레임 계산 (FPS 30 기준):**
- Frame 30 = 1초 시점
- Frame 60 = 2초 시점
- Frame 150 = 5초 시점

## 버그 분석 가이드

| 증상 | 확인할 파일 | 가능한 원인 |
|------|------------|-------------|
| 클릭해도 반응 없음 | events.json + console.json | 이벤트 핸들러 에러 |
| 화면 깜빡임 | video + events.json | 불필요한 리렌더링 |
| 데이터 안 나옴 | network.json + console.json | API 실패, CORS |
| 실시간 업데이트 안 됨 | websocket.json | WS 연결 끊김 |
| 느린 응답 | network.json (duration_ms) | 서버 지연 |

## 제미나이 제안 대비 개선점

| 항목 | 제미나이 제안 | RealitySync |
|------|--------------|-------------|
| 화면 캡처 | mss (외부 캡처) | Playwright 내장 (더 정확) |
| 입력 캡처 | pynput (OS 레벨) | 브라우저 이벤트 (요소 셀렉터 포함) |
| 콘솔 로그 | 없음 | 전체 캡처 + 스택트레이스 |
| 네트워크 | 없음 | 전체 HTTP 요청/응답 |
| WebSocket | 없음 | 모든 메시지 캡처 |
| 디버깅 도구 | 없음 | Playwright 트레이스 |
| 타임라인 | 없음 | 통합 시간순 뷰 |

## 라이선스

MIT License
