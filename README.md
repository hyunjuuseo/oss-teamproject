# oss-teamproject
# Legibly
## 1. What it does
legibly는 손글씨 이미지에서 텍스트를 추출하고 읽기 쉽게 정리해 주는 Python 패키지입니다.

사용자가 촬영하거나 저장한 손글씨 이미지를 입력하면 이미지 전처리, 글자 영역 분석, 손글씨 OCR, 텍스트 정리 과정을 거쳐 디지털 텍스트로 변환합니다. 또한 인식이 불확실한 부분은 별도로 표시하여 사용자가 직접 확인하고 수정할 수 있도록 합니다.

주요 기능
- 이미지 전처리: 사진의 기울기, 명암, 그림자 등을 보정하고 잡음을 제거합니다.
- 글자 영역 분석: 이미지에서 텍스트가 있는 영역을 찾아냅니다.
- 손글씨 인식: 한글, 영어, 숫자로 작성된 손글씨를 텍스트로 변환합니다.
- 텍스트 정리: 줄바꿈, 문단, 공백 등을 정돈하여 가독성을 높입니다.
- 불확실 영역 표시: 인식 정확도가 낮은 부분을 별도로 표시합니다.
- 결과 저장: 정리된 텍스트는 TXT 파일로, OCR 결과, 신뢰도 및 불확실한 영역 정보는 JSON 파일로 저장합니다.

대상 사용자
수업 필기나 개인 메모 등을 디지털 문서로 정리하고 싶은 대학생 및 일반 사용자입니다.

개발 목표
손글씨를 일일이 다시 타이핑해야 하는 번거로움을 줄이고, 필기 내용을 보다 쉽고 효율적으로 관리할 수 있도록 하는 것입니다.

## 2. Installation
**요구 사항:** Python 3.9 이상이 필요합니다. 기본 의존성인 Pillow(>= 9.0), NumPy, OpenCV는 함께 자동으로 설치됩니다.

### 저장소에서 설치하기 (현재 권장)

v0.2.0은 아직 TestPyPI와 PyPI에 올라가 있지 않습니다. Python만 설치된 PC에서는 아래 순서대로 설치하세요.

**1. 코드 받기**

git이 있으면:

```bash
git clone https://github.com/hyunjuuseo/oss-teamproject.git
cd oss-teamproject
```

git이 없으면 [저장소 페이지](https://github.com/hyunjuuseo/oss-teamproject)에서 **Code → Download ZIP**을 누르고, 압축을 푼 `oss-teamproject-main` 폴더로 이동합니다.

**2. 가상환경 만들고 켜기**

Windows (PowerShell):

```powershell
python -m venv .venv
Set-ExecutionPolicy -Scope Process Bypass
.\.venv\Scripts\Activate.ps1
```

`Set-ExecutionPolicy`는 지금 열린 창에서만 스크립트 실행을 허용합니다. 이 줄이 없으면 `Activate.ps1`이 보안 오류로 막힐 수 있습니다.

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**3. OCR 기능과 함께 설치 (1~2분)**

```bash
python -m pip install ".[ocr]"
```

테스트까지 실행하려면 `".[ocr,test]"`, 코드를 고치면서 쓰려면 `-e ".[ocr]"`로 설치합니다.

**4. 실행해 보기**

```bash
legibly docs/ocr-samples/ko-01.png --output results
```

`Restoration completed.`가 나오면 성공입니다. `results/result.txt`에 `오늘은도서관에서운영체제를공부했다`가 저장됩니다. 첫 실행 때 OCR 모델을 내려받으므로 인터넷 연결이 필요합니다.

### TestPyPI에서 설치하기 (v0.2.0 배포 후)

v0.2.0부터 TestPyPI 배포 이름은 `legibly-ocr`입니다. 배포가 완료되면 아래 명령어로 설치할 수 있습니다. Python에서 가져오는 모듈 이름과 CLI 명령은 모두 `legibly`입니다.

```bash
pip install -i https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ "legibly-ocr[ocr]==0.2.0"
```

> `--extra-index-url https://pypi.org/simple/` 옵션은 Pillow 같은 의존성 패키지를 실제 PyPI에서 받아오도록 합니다. TestPyPI에는 이런 패키지가 없을 수 있기 때문입니다.

### PyPI에서 설치하기 (정식 배포 후)

Legibly가 PyPI에 정식으로 배포되면 아래 명령어로 설치할 수 있습니다.

```bash
pip install legibly-ocr
```

테스트 도구(pytest)까지 함께 설치하려면 아래 명령어를 사용하세요.

```bash
pip install "legibly-ocr[test]"
```

OCR 인식 기능은 기본 설치에 포함되지 않습니다. 필요할 때만 다음 extra를 설치하세요.

```bash
pip install "legibly-ocr[ocr]"
```

`recognize()`는 [RapidOCR](https://github.com/RapidAI/RapidOCR)와 한글 손글씨 인식 모델 [korean-handwriting-rec](https://huggingface.co/Rebeccaaaaaaaa/korean-handwriting-rec)(Apache-2.0, PP-OCRv5를 AI Hub 손글씨 데이터로 추가 학습한 모델)을 사용합니다. CPU에서 동작하며, 첫 실행 때 모델(약 15MB)을 Hugging Face에서 내려받으므로 인터넷 연결이 필요합니다. 이미지는 외부 서버로 전송되지 않습니다. 모델의 학습 데이터(AI Hub)는 별도의 이용 조건이 있으니 상업적으로 사용하기 전에 확인하세요.

이 모델은 과학기술정보통신부의 재원으로 한국지능정보사회진흥원(NIA)의 지원을 받아 구축된 [AI Hub](https://www.aihub.or.kr) 데이터로 학습되었습니다. ([AI Hub 이용정책](https://www.aihub.or.kr/intrcn/guid/usagepolicy.do?currMenu=151&topMenu=105))

### 설치 확인하기

```bash
python -c "import legibly; print('Legibly가 정상적으로 설치되었습니다!')"
```

## 3. Quick start

설치는 [2. Installation](#2-installation)의 "저장소에서 설치하기"를 따르세요. 아래 `lecture.png`는 내 손글씨 이미지 경로로 바꿔 씁니다.

### CLI 사용법

```bash
legibly lecture.png --output results --threshold 0.6
```

- lecture.png: 입력 손글씨 이미지(JPG, JPEG, PNG)
- --output: 결과 저장 폴더 (기본값: output)
- --threshold: OCR 신뢰도 임계값 (기본값: 0.6)

### Python 사용법

```python
from legibly.pipeline import restore

result = restore(
    image_path="lecture.png",
    output_dir="results",
    threshold=0.6
)

print(result["text"])
```

### 웹 화면 사용법

설치를 마친 뒤 저장소 폴더에서 아래 명령을 실행하고, 브라우저에서 http://localhost:8000 을 엽니다.

```bash
python frontend/server.py
```

- 사진을 찍거나 앨범에서 고른 뒤 "텍스트로 변환"을 누르면 `restore()`로 글자를 읽습니다.
- 불확실한 단어는 형광펜으로 표시되고, 눌러서 고칠 수 있습니다. 결과는 복사하거나 TXT·JSON으로 저장합니다.
- `frontend/index.html`을 파일로 직접 열면 변환되지 않습니다. 반드시 위 명령으로 서버를 켜고 접속하세요.
- 끝내려면 터미널에서 `Ctrl+C`를 누릅니다.

### 실행 예시

![한국어 테스트 이미지](https://raw.githubusercontent.com/hyunjuuseo/oss-teamproject/main/docs/ocr-samples/ko-01.png)

```bash
legibly docs/ocr-samples/ko-01.png --output results
```

실제 테스트에서 확인한 인식 결과:

```text
오늘은도서관에서운영체제를공부했다
```

위 이미지는 손글씨 글꼴로 제작한 테스트 이미지입니다.
이미지 품질에 따라 인식 오류나 띄어쓰기 누락이 발생할 수 있습니다.

### 출력 결과

| 파일명 | 설명 |
| --- | --- |
| processed.png | 전처리된 이미지 |
| result.txt | 정리된 텍스트 |
| result.json | OCR 결과, 신뢰도 및 불확실한 영역 정보 |

신뢰도가 임계값보다 낮은 단어는 `[?단어?]` 형식으로 표시합니다.
이는 사용자가 직접 확인하거나 수정해야 하는 단어를 의미합니다.

### 주요 복원 함수

| 모듈 | 함수 | 설명 |
| --- | --- | --- |
| filters | load_image() | 이미지 불러오기 |
| filters | to_grayscale() | 회색조 변환 |
| filters | remove_noise() | 이미지 잡음 제거 |
| filters | sharpen() | 이미지 선명화 |
| correct | enhance_contrast() | 이미지 대비 향상 |
| correct | deskew() | 이미지 기울기 보정 |
| core | preprocess_image() | 이미지 전처리 및 저장 |
| core | detect_text_regions() | 줄 단위 글자 영역 탐지 |
| regions | deskew_like() | OCR용 이미지 기울기 보정 |
| regions | recrop_regions() | OCR용 글자 영역 재추출 |
| ocr | recognize() | 손글씨 텍스트 인식 |
| text | clean_text() | 인식된 텍스트 정리 |
| text | mark_uncertain() | 낮은 신뢰도의 결과 표시 |
| pipeline | restore() | 전체 복원 과정 실행 |

### 도움말 확인

```bash
legibly --help
```

## 4. Dependencies

| 라이브러리 | 버전 요구 사항 | 용도 | 라이선스 |
| --- | --- | --- | --- |
| Pillow | >=9.0 | 이미지 처리 | HPND |
| NumPy | 별도 지정 없음 | 이미지 배열 연산 | BSD-3-Clause |
| OpenCV | 별도 지정 없음 | 이미지 전처리 및 보정 | Apache-2.0 |
| RapidOCR | >=3,<4 | 문자 인식 | Apache-2.0 |
| ONNX Runtime | 별도 지정 없음 | OCR 모델 실행 | MIT |
| Hugging Face Hub | 별도 지정 없음 | OCR 모델 다운로드 | Apache-2.0 |
| pytest | 별도 지정 없음 | 테스트 실행 | MIT |

OCR 관련 라이브러리는 ocr extra를 통해 설치합니다.
테스트 도구는 test extra를 통해 설치합니다.

## 5. Tests

저장소 최상위 폴더에서 다음 명령어를 실행합니다.

```bash
python -m pip install -e ".[ocr,test]"
python -m pytest tests/ -v
```

테스트는 개별 함수, 전체 복원 파이프라인 및 CLI의 동작을 검증합니다.

테스트 파일은 `tests/` 폴더에 모듈마다 하나씩 만들고, 이름은 모듈 이름을 따릅니다. (예: `src/legibly/text.py` → `tests/test_text.py`)

최종 통합 테스트 결과: 119개 테스트 모두 통과.

## 6. Documentation
Legibly의 프로젝트 설명과 함수별 API 문서는 MkDocs를 통해 제공됩니다.

- **GitHub Repository:** [https://github.com/hyunjuuseo/oss-teamproject](https://github.com/hyunjuuseo/oss-teamproject)
- **Documentation:** [https://hyunjuuseo.github.io/oss-teamproject/](https://hyunjuuseo.github.io/oss-teamproject/)
- **API Reference:** [https://hyunjuuseo.github.io/oss-teamproject/api/](https://hyunjuuseo.github.io/oss-teamproject/api/)
- **Project Proposal:** [docs/proposal.md](https://github.com/hyunjuuseo/oss-teamproject/blob/main/docs/proposal.md)
- **Team Rules:** [docs/team-rules.md](https://github.com/hyunjuuseo/oss-teamproject/blob/main/docs/team-rules.md)

각 함수의 매개변수, 반환값, 예외 상황 및 사용 예시는 API 문서에서 확인할 수 있습니다.

문서는 GitHub Actions를 통해 `main` 브랜치의 변경 사항이 자동으로 반영되도록 구성되어 있습니다.


## 7. Release
- 현재 버전: v0.2.0 (저장소에서 설치: [2. Installation](#2-installation) 참고)
- TestPyPI: `legibly-ocr` 이름으로 배포 예정 (아직 업로드 전)

## 8. Team
팀원
-  강민채/ ouo417
- 차서현 / chash060919
- 윤채린/ 13ychaelin06
- 서현주 / hyunjuuseo
- 박별 / kpstar1111


팀 협업 규칙
우리 팀은 원활한 협업과 코드 품질 관리를 위해 GitHub Flow를 기반으로 프로젝트를 진행합니다.

- 모든 작업은 기능별 브랜치에서 진행합니다.
- 작업을 시작하기 전에 GitHub Issue를 생성합니다.
- 모든 변경 사항은 Pull Request(PR)를 통해 제출합니다.
- 작성자를 제외한 최소 2명의 팀원이 코드 리뷰를 진행합니다.
- AI 도구를 사용한 경우 PR에 사용 내역을 작성합니다.
- 모든 팀원은 자신이 작성한 코드를 이해하고 직접 테스트해야 합니다.
## 9. License

Legibly 프로젝트는 **MIT License**를 따릅니다.

MIT License는 저작권 및 라이선스 고지 유지 등의 조건을 준수하는 범위에서 소프트웨어의 사용, 수정 및 재배포를 허용합니다.

라이선스 전문은 [LICENSE](https://github.com/hyunjuuseo/oss-teamproject/blob/main/LICENSE)를 참고하세요.
