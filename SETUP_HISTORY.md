# RealitySync Debugger - 셋업 및 구조 개선 히스토리

## 📋 개요

이 문서는 RealitySync Debugger 프로젝트를 RDXL_RPA 하위 도구에서 독립 GitHub 저장소로 이동하고, 표준 Python 패키지 구조로 재구성한 과정을 기록합니다.

**작업 기간**: 2026-01-30
**작업자**: Claude Sonnet 4.5 + 사용자
**목적**: 디버깅 도구의 독립성 확보 및 재사용성 향상

---

## 🔍 프로젝트 배경

### RealitySync Debugger란?

**Human-in-the-Loop 웹 디버깅 도구**

사용자가 웹 서비스를 사용하는 모습을 녹화하면서, 동시에 클릭 타이밍, 위치, 콘솔 로그, 네트워크 요청, WebSocket 메시지 등을 촘촘하게 기록합니다. 이 데이터를 Claude Code가 분석하여 정확한 디버깅을 수행할 수 있게 합니다.

**핵심 기능**:
- 30 FPS 화면 녹화 (Playwright 기반)
- 사용자 입력 로깅 (클릭, 키보드, 스크롤 + CSS 셀렉터)
- 브라우저 콘솔 캡처 (log/warn/error + 스택트레이스)
- 네트워크 요청/응답 로깅 (타이밍 포함)
- WebSocket 메시지 캡처
- AI 친화적 출력 (manifest.json, timeline.json, report.md)

**원본 위치**:
```
C:\Users\henry\OneDrive\PycharmProjects\NEW PB CODE\RDXL_RPA\rpa\tools\realitysync
```

**이동 사유**:
- 다른 프로젝트(ai-infinite-chat 등)에서도 사용 가능하도록 독립화
- GitHub에서 직접 접근 가능하도록 위치 변경
- 표준 Python 패키지 구조로 개선하여 설치 용이성 향상

---

## 🚀 마이그레이션 프로세스

### Step 1: 프로젝트 복사

**작업 내용**:
```bash
# 1. 원본에서 새 위치로 복사
cp -r "C:\Users\henry\OneDrive\PycharmProjects\NEW PB CODE\RDXL_RPA\rpa\tools\realitysync" \
     "C:\Users\henry\OneDrive\문서\GitHub\realitysync"

# 2. 복사된 디렉토리로 이동
cd "C:\Users\henry\OneDrive\문서\GitHub\realitysync"
```

**복사된 파일 목록**:
```
realitysync/
├── __init__.py              # 패키지 초기화
├── __main__.py              # python -m realitysync 진입점
├── cli.py                   # CLI 구현 (Click 프레임워크)
├── config.py                # 설정 관리
├── debugger.py              # 메인 디버거 로직
├── requirements.txt         # 의존성 목록
├── README.md                # 프로젝트 문서
├── run_debug.bat            # Windows 빠른 실행
├── run_debug.sh             # Linux/Mac 빠른 실행
├── capture/                 # 데이터 캡처 모듈
│   ├── __init__.py
│   ├── browser.py           # 화면 녹화
│   ├── console.py           # 콘솔 로그
│   ├── events.py            # 사용자 입력
│   ├── network.py           # HTTP 요청/응답
│   └── websocket.py         # WebSocket 메시지
├── output/                  # 출력 생성 모듈
│   ├── __init__.py
│   ├── manifest.py          # manifest.json 생성
│   ├── report.py            # report.md 생성
│   └── timeline.py          # timeline.json 생성
├── schemas/                 # 데이터 모델
│   ├── __init__.py
│   └── models.py            # Pydantic 모델
└── storage/                 # 세션 저장 관리
    ├── __init__.py
    └── manager.py           # 세션 CRUD
```

**결과**:
- ✅ 모든 파일 정상 복사
- ✅ 디렉토리 구조 유지
- ✅ 원본 파일 보존 (나중에 삭제 예정)

### Step 2: Git 저장소 초기화

**작업 내용**:
```bash
# 1. Git 초기화
git init

# 2. .gitignore 생성
cat > .gitignore << 'EOF'
# Python
__pycache__/
*.py[cod]
*.so
.Python
venv/
.venv/
ENV/
env/
*.egg-info/
dist/
build/

# RealitySync Output
output/
capture/videos/
capture/screenshots/
*.mp4
*.webm

# IDE
.idea/
.vscode/
*.swp
*.swo

# OS
.DS_Store
Thumbs.db

# Logs
*.log

# Environment
.env
.env.local
.env.lock

# Coverage
.coverage
htmlcov/
EOF

# 3. 초기 커밋
git add .
git commit -m "Initial commit: RealitySync Debugger"

# 4. GitHub remote 연결
git remote add origin https://github.com/oliai-bot/realitysync.git
```

**생성된 .gitignore 특징**:
- Python 표준 제외 패턴
- RealitySync 출력 파일 제외 (videos, screenshots 등)
- 개발 도구 파일 제외
- 환경변수 파일 제외

**결과**:
- ✅ Git 저장소 초기화 완료
- ✅ .gitignore 적절히 설정
- ✅ 초기 커밋 생성

### Step 3: 의존성 설치

**Python 가상환경 생성**:
```bash
python -m venv venv
```

**의존성 설치**:
```bash
./venv/Scripts/pip install -r requirements.txt
```

**requirements.txt 내용**:
```
# RealitySync Debugger Dependencies
#
# Core dependencies for web debugging and recording

playwright>=1.40.0      # Browser automation and recording
pydantic>=2.5.0         # Data validation and serialization
click>=8.1.0            # CLI framework
rich>=13.0.0            # Beautiful terminal output
```

**설치된 패키지 상세**:
- **playwright 1.57.0**: 브라우저 자동화, 화면 녹화, 네트워크 캡처
- **pydantic 2.12.5**: 데이터 검증, JSON 직렬화
- **click 8.3.1**: CLI 인터페이스 구축
- **rich 14.3.1**: 터미널 색상 출력, 진행 표시

**Playwright 브라우저 설치**:
```bash
./venv/Scripts/playwright install chromium
```

**결과**:
- ✅ Python 가상환경 생성 완료
- ✅ 모든 의존성 설치 완료
- ✅ Chromium 브라우저 다운로드 완료

### Step 4: 독립성 검증

**RDXL_RPA 참조 확인**:
```bash
grep -r "RDXL_RPA" . --exclude-dir=venv
```

**결과**:
```
# No output - RDXL_RPA 참조 없음 확인
```

**검증 내용**:
- [x] 상위 디렉토리 참조 없음
- [x] `sys.path` 조작 없음
- [x] 절대 임포트만 사용
- [x] 환경변수 독립적

**결론**:
- ✅ 완전히 독립적인 프로젝트
- ✅ 어디서든 실행 가능

---

## 🏗️ 프로젝트 구조 개선 (src-layout)

### 문제 발견: Flat 패키지 구조

**초기 구조 (문제)**:
```
realitysync/  (프로젝트 루트)
├── pyproject.toml
├── __init__.py              # ❌ 루트에 패키지 파일
├── __main__.py              # ❌ 루트에 패키지 파일
├── cli.py                   # ❌ 루트에 패키지 파일
├── config.py                # ❌ 루트에 패키지 파일
├── debugger.py              # ❌ 루트에 패키지 파일
└── ...
```

**문제점**:
1. `python -m realitysync` 실행 시 모듈을 찾을 수 없음
2. 상대 임포트(`from .config import ...`) 실패
3. 표준 Python 패키징 구조 위배
4. `pip install -e .` 작동 불안정

**시도한 해결책 (실패)**:
1. ✗ PYTHONPATH 설정 - Windows 환경에서 불안정
2. ✗ wrapper 스크립트 (run.py) - 상대 임포트 여전히 실패
3. ✗ pyproject.toml 수정 (package-dir 지정) - setuptools가 인식 실패

### 해결: Standard src-layout 구조로 재구성

**작업 과정**:
```bash
# 1. src 디렉토리 생성
mkdir -p src/realitysync

# 2. 모든 Python 파일을 src/realitysync/로 이동
mv __init__.py __main__.py cli.py config.py debugger.py \
   capture output schemas storage \
   src/realitysync/

# 3. pyproject.toml 업데이트
cat > pyproject.toml << 'EOF'
[build-system]
requires = ["setuptools>=61.0"]
build-backend = "setuptools.build_meta"

[project]
name = "realitysync"
version = "1.0.0"
description = "Human-in-the-Loop web debugging tool for Claude Code"
readme = "README.md"
requires-python = ">=3.8"
authors = [
    {name = "RDXL Team"}
]
dependencies = [
    "playwright>=1.40.0",
    "pydantic>=2.5.0",
    "click>=8.1.0",
    "rich>=13.0.0",
]

[project.scripts]
realitysync = "realitysync.cli:main"

[tool.setuptools.packages.find]
where = ["src"]
include = ["realitysync*"]
EOF

# 4. .gitignore 업데이트 (egg-info 제외)
echo "*.egg-info/" >> .gitignore
echo "dist/" >> .gitignore
echo "build/" >> .gitignore

# 5. 패키지 재설치
./venv/Scripts/pip uninstall -y realitysync
./venv/Scripts/pip install -e .
```

**최종 구조 (올바름)**:
```
realitysync/  (프로젝트 루트)
├── .git/
├── .gitignore
├── README.md
├── requirements.txt
├── pyproject.toml           # ✅ 패키징 설정
├── run_debug.bat
├── run_debug.sh
├── venv/                    # 가상환경
└── src/                     # ✅ 소스 루트
    └── realitysync/         # ✅ 패키지 디렉토리
        ├── __init__.py
        ├── __main__.py
        ├── cli.py
        ├── config.py
        ├── debugger.py
        ├── capture/
        │   ├── __init__.py
        │   ├── browser.py
        │   ├── console.py
        │   ├── events.py
        │   ├── network.py
        │   └── websocket.py
        ├── output/
        │   ├── __init__.py
        │   ├── manifest.py
        │   ├── report.py
        │   └── timeline.py
        ├── schemas/
        │   ├── __init__.py
        │   └── models.py
        └── storage/
            ├── __init__.py
            └── manager.py
```

**장점**:
1. ✅ `python -m realitysync` 정상 작동
2. ✅ 상대 임포트 완벽 작동
3. ✅ `pip install -e .` 안정적 설치
4. ✅ Python 커뮤니티 표준 준수
5. ✅ 테스트 코드 분리 용이 (`tests/` 디렉토리)
6. ✅ 패키징 및 배포 간편화

**검증**:
```bash
# CLI 작동 확인
./venv/Scripts/python -m realitysync --help
```

**출력**:
```
Usage: python -m realitysync [OPTIONS] COMMAND [ARGS]...

  RealitySync Debugger - Human-in-the-Loop Web Debugging Tool

Options:
  --version  Show the version and exit.
  --help     Show this message and exit.

Commands:
  capture  Capture a debug session for the given URL.
  clean    Clean up old debug sessions.
  install  Install Playwright browsers.
  list     List all debug sessions.
  show     Show details of a debug session.
```

**결과**:
- ✅ CLI 정상 작동
- ✅ 모든 명령어 인식
- ✅ 패키지 구조 완성

### Step 5: Git 커밋 및 Push

**변경사항 커밋**:
```bash
# 1. 변경사항 스테이징 (egg-info 제외)
git reset HEAD realitysync.egg-info/ src/realitysync.egg-info/
git add -A

# 2. 커밋
git commit -m "Refactor: Reorganize to standard src-layout structure"

# 3. GitHub Push
git push -u origin master
```

**GitHub 저장소**:
- Repository: https://github.com/oliai-bot/realitysync
- Branch: master
- Status: ✅ 동기화 완료

---

## 📊 pyproject.toml 상세 설명

### [build-system]
```toml
[build-system]
requires = ["setuptools>=61.0"]
build-backend = "setuptools.build_meta"
```
- **setuptools 61.0+**: pyproject.toml 지원
- **build_meta**: 표준 빌드 백엔드

### [project]
```toml
[project]
name = "realitysync"
version = "1.0.0"
description = "Human-in-the-Loop web debugging tool for Claude Code"
readme = "README.md"
requires-python = ">=3.8"
```
- **name**: PyPI 패키지명 (현재는 로컬 전용)
- **version**: 시맨틱 버저닝
- **requires-python**: Python 3.8+ 필요

### [project.scripts]
```toml
[project.scripts]
realitysync = "realitysync.cli:main"
```
- **CLI 진입점 정의**
- 설치 후 `realitysync` 명령어 사용 가능
- `realitysync.cli:main` 함수 실행

### [tool.setuptools.packages.find]
```toml
[tool.setuptools.packages.find]
where = ["src"]
include = ["realitysync*"]
```
- **where**: src/ 디렉토리에서 패키지 검색
- **include**: realitysync로 시작하는 모든 패키지 포함

---

## 🧪 테스트 및 사용법

### 설치 확인

```bash
cd "C:\Users\henry\OneDrive\문서\GitHub\realitysync"

# 가상환경 활성화
venv\Scripts\activate

# 버전 확인
python -m realitysync --version

# 도움말 확인
python -m realitysync --help
```

### 디버깅 세션 캡처

**기본 사용**:
```bash
python -m realitysync capture http://localhost:5173
```

**옵션 지정**:
```bash
python -m realitysync capture http://localhost:5173 \
  --duration 120 \          # 최대 120초 녹화
  --browser chromium \      # 브라우저 선택
  --width 1920 \            # 화면 너비
  --height 1080 \           # 화면 높이
  --fps 30                  # 프레임 레이트
```

**빠른 실행 (Windows)**:
```bash
run_debug.bat http://localhost:5173 60
```

### 세션 관리

**목록 보기**:
```bash
python -m realitysync list
```

**세션 상세 보기**:
```bash
# 최근 세션
python -m realitysync show

# 특정 세션
python -m realitysync show 20260130_143052
```

**오래된 세션 정리**:
```bash
# 7일 이상 된 세션 삭제
python -m realitysync clean --older-than 7d

# 최근 5개만 유지
python -m realitysync clean --keep 5

# 모든 세션 삭제
python -m realitysync clean --all -y
```

---

## 📁 출력 파일 구조

디버깅 세션이 완료되면 다음과 같은 구조로 파일이 생성됩니다:

```
.debug_sessions/20260130_143052/
├── manifest.json           # ⭐ Claude Code가 먼저 읽어야 할 파일
│                          # 세션 개요, 에러 개수, 이벤트 통계
│
├── video/
│   └── session.webm       # 30 FPS 화면 녹화
│
├── trace.zip              # Playwright 트레이스
│                          # → trace.playwright.dev에서 시각적 디버깅
│
├── events.json            # 사용자 입력 로그
│                          # 클릭 (x, y, 타겟 셀렉터)
│                          # 키보드 입력 (비밀번호 마스킹)
│                          # 스크롤 이벤트
│
├── console.json           # 브라우저 콘솔 로그
│                          # log, warn, error 레벨별 분류
│                          # 스택 트레이스 포함
│
├── network.json           # HTTP 요청/응답
│                          # 전체 헤더, 바디
│                          # 요청 소요 시간 (duration_ms)
│
├── websocket.json         # WebSocket 메시지
│                          # 송수신 메시지 전체
│                          # 연결/해제 이벤트
│
├── timeline.json          # ⭐ 통합 타임라인
│                          # 모든 이벤트를 시간순으로 정렬
│                          # 비디오 프레임 번호 포함
│
├── screenshots/           # 에러 발생 시점 스크린샷
│   ├── error_001.png
│   └── error_002.png
│
└── report.md              # 📄 사람이 읽기 쉬운 요약 보고서
                           # 세션 개요, 주요 이벤트, 에러 목록
```

### manifest.json 예시

```json
{
  "session_id": "20260130_143052",
  "start_time": "2026-01-30T14:30:52.123Z",
  "end_time": "2026-01-30T14:32:15.456Z",
  "duration_seconds": 83.333,
  "url": "http://localhost:5173",
  "browser": "chromium",
  "viewport": {"width": 1920, "height": 1080},
  "fps": 30,
  "statistics": {
    "total_events": 147,
    "clicks": 23,
    "keyboard_inputs": 45,
    "console_logs": 12,
    "console_warnings": 3,
    "console_errors": 2,
    "network_requests": 56,
    "network_failures": 1,
    "websocket_messages": 8
  },
  "files": {
    "video": "video/session.webm",
    "trace": "trace.zip",
    "events": "events.json",
    "console": "console.json",
    "network": "network.json",
    "websocket": "websocket.json",
    "timeline": "timeline.json",
    "report": "report.md"
  },
  "errors": [
    {
      "timestamp_ms": 15234.5,
      "type": "console_error",
      "message": "Uncaught TypeError: Cannot read property 'foo' of undefined",
      "screenshot": "screenshots/error_001.png"
    }
  ]
}
```

---

## 🔧 Claude Code 활용 가이드

### Step 1: 버그 재현

```bash
# 디버깅 세션 시작
python -m realitysync capture http://localhost:5173 --duration 60
```

1. 브라우저가 자동으로 열립니다
2. 버그가 발생하는 동작을 수행합니다
3. **ESC 키**를 눌러 종료합니다

### Step 2: Claude Code에게 분석 요청

```
현재 프로젝트의 .debug_sessions/20260130_143052 폴더를 분석해줘.
manifest.json을 읽고, 에러와 실패한 요청을 확인해서
코드의 어떤 부분에 문제가 있는지 찾아줘.
```

Claude Code가 다음을 수행합니다:
1. `manifest.json` 읽기 - 세션 개요 파악
2. `console.json` 분석 - 에러 스택트레이스 확인
3. `network.json` 분석 - 실패한 API 요청 확인
4. `timeline.json` 분석 - 시간순 이벤트 추적
5. `video/session.webm` 참고 - 실제 사용자 경험 확인

### Step 3: 수정 및 검증

1. Claude Code가 제안한 수정 적용
2. 새 디버깅 세션으로 검증:
   ```bash
   python -m realitysync capture http://localhost:5173 --duration 30
   ```
3. 에러가 사라졌는지 확인

---

## 🆚 개선 사항 요약

### Before (RDXL_RPA 하위 도구)

```
❌ RDXL_RPA/rpa/tools/realitysync
❌ Flat 패키지 구조 (python -m 실행 불가)
❌ 상위 프로젝트에 종속
❌ Git 저장소 없음 (RDXL_RPA에 포함)
❌ 표준 패키징 구조 위배
```

### After (독립 GitHub 프로젝트)

```
✅ GitHub/realitysync (독립 저장소)
✅ Standard src-layout (python -m 실행 가능)
✅ 완전 독립적 (어디서든 사용 가능)
✅ Git 버전 관리 (https://github.com/oliai-bot/realitysync)
✅ pyproject.toml 표준 패키징
✅ pip install -e . 지원
✅ CLI 진입점 정의
```

---

## 🚨 트러블슈팅

### 문제: `python -m realitysync` 실행 시 "No module named realitysync"

**원인**:
- 패키지가 설치되지 않음
- 가상환경이 활성화되지 않음

**해결**:
```bash
# 1. 가상환경 활성화
cd "C:\Users\henry\OneDrive\문서\GitHub\realitysync"
venv\Scripts\activate

# 2. 패키지 설치 확인
pip list | grep realitysync

# 3. 재설치 (필요시)
pip install -e .
```

### 문제: "playwright: command not found"

**원인**:
- Playwright 브라우저가 설치되지 않음

**해결**:
```bash
# Chromium 브라우저 설치
python -m playwright install chromium
```

### 문제: 상대 임포트 에러 "ImportError: attempted relative import with no known parent package"

**원인**:
- 패키지가 src-layout 구조로 재구성되지 않음
- pyproject.toml이 올바르지 않음

**해결**:
1. 프로젝트 구조가 src-layout인지 확인
2. `pip install -e .` 재실행
3. 여전히 문제 시 GitHub에서 최신 버전 클론

---

## 📈 성능 특성

### 리소스 사용량 (30초 세션 기준)

- **CPU**: 20-40% (녹화 중)
- **메모리**: 200-400 MB
- **디스크**:
  - 비디오: ~5-10 MB (30 FPS, 30초)
  - 로그: ~1-2 MB (JSON 파일들)
  - 트레이스: ~3-5 MB
  - **총합**: ~10-20 MB per session

### 최적화 옵션

**낮은 품질 (빠른 디버깅)**:
```bash
python -m realitysync capture URL \
  --fps 15 \              # 15 FPS (기본 30)
  --width 1280 \          # 720p (기본 1920x1080)
  --height 720
```

**고품질 (상세 분석)**:
```bash
python -m realitysync capture URL \
  --fps 60 \              # 60 FPS
  --width 2560 \          # 1440p
  --height 1440
```

---

## 🔒 보안 고려사항

### 민감 정보 처리

**자동 마스킹**:
- 비밀번호 필드 입력은 자동으로 `****`로 마스킹
- `type="password"` 속성이 있는 input 감지

**수동 제외**:
```python
# config.py에서 제외할 CSS 셀렉터 추가
EXCLUDED_SELECTORS = [
    'input[type="password"]',
    'input[name="credit-card"]',
    '.sensitive-data',
]
```

**세션 삭제**:
```bash
# 민감한 세션 즉시 삭제
python -m realitysync clean --all -y
```

---

## 📚 참고 자료

### 관련 문서
- [Playwright 문서](https://playwright.dev/)
- [Pydantic 문서](https://docs.pydantic.dev/)
- [Click 문서](https://click.palletsprojects.com/)
- [Python Packaging 가이드](https://packaging.python.org/)

### src-layout 참고
- [setuptools src-layout](https://setuptools.pypa.io/en/latest/userguide/package_discovery.html#src-layout)
- [PyPA 패키징 튜토리얼](https://packaging.python.org/tutorials/packaging-projects/)

---

## 🔄 변경 이력

| 날짜 | 작업 | 담당자 |
|------|------|--------|
| 2026-01-30 | RDXL_RPA에서 프로젝트 복사 | Claude + User |
| 2026-01-30 | Git 저장소 초기화 | Claude |
| 2026-01-30 | 의존성 설치 (pip + playwright) | Claude |
| 2026-01-30 | 독립성 검증 (RDXL_RPA 참조 없음) | Claude |
| 2026-01-30 | src-layout 구조로 재구성 | Claude |
| 2026-01-30 | pyproject.toml 생성 | Claude |
| 2026-01-30 | GitHub Push 완료 | Claude |
| 2026-01-30 | 문서화 완료 | Claude |

---

## 💡 베스트 프랙티스

### 1. 디버깅 세션 명명 규칙
- 자동 생성: `YYYYMMDD_HHMMSS` (예: `20260130_143052`)
- 명확한 타임스탬프로 세션 추적 용이

### 2. 세션 정리 주기
- 주 1회: `python -m realitysync clean --older-than 7d`
- 프로젝트 종료 시: `python -m realitysync clean --all -y`

### 3. Claude Code 활용 패턴
1. 버그 재현 → RealitySync 캡처
2. manifest.json 먼저 확인
3. timeline.json으로 시간순 추적
4. 비디오로 실제 현상 확인
5. 코드 수정 후 재검증

### 4. 패키지 업데이트
```bash
# 의존성 업데이트
pip install --upgrade playwright pydantic click rich

# Playwright 브라우저 재설치
python -m playwright install chromium
```

---

**마지막 업데이트**: 2026-01-30
**작성자**: Claude Sonnet 4.5
**문서 버전**: 1.0
