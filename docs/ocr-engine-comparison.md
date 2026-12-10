# OCR Engine Comparison: EasyOCR vs Tesseract

## Experiment

EasyOCR와 Tesseract를 같은 한글·영어 필기체 이미지 6장에 실행하고, 원문과 출력의 문자 오류율(CER)을 비교했다. 샘플은 [Nanum Pen Script](https://github.com/google/fonts/tree/main/ofl/nanumpenscript) 필기체 글꼴로 만든 합성 이미지다. 같은 글꼴 기반의 제한된 실험이므로 실제 작성자 필기체 전체의 성능을 대표하지는 않는다.

- 실행 날짜: EasyOCR 2026-12-02, Tesseract `kor+eng` 재측정 2026-12-10.
- EasyOCR 실행 환경: macOS arm64, Python 3.14, CPU. EasyOCR 1.7.2, PyTorch 2.15.0, `ko`와 `en` 모델을 사용했다.
- Tesseract 재실행 환경: macOS arm64, Python 3.12.16, Tesseract 5.5.4, tesserocr 2.13.0. 여섯 이미지 모두 `kor+eng`와 한 줄 이미지용 `PSM 7`로 측정했다. 이번 실행의 `kor.traineddata` SHA-256은 `6b85e11d9bbf07863b97b3523b1b112844c43e713df8b66418a081fd1060b3b2`, `eng.traineddata` SHA-256은 `7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2`다.
- 샘플: 한글 3장, 영어 3장. 각 이미지에 정답 문장 하나를 넣었다. `ko-02`, `en-02`는 약간 기울였고 `ko-03`, `en-03`은 대비를 낮추고 흐림을 더했다.
- 글꼴 크기: 112 px. 이미지 크기: 2300 × 240 px.
- CER은 NFC 정규화와 앞뒤·중복 공백 정리 뒤, 공백과 문장부호를 포함해 계산했다. `CER = 편집 거리(삽입 + 삭제 + 대치) / 정답 문자 수`.
- 샘플 이미지와 생성·비교 스크립트는 [`docs/ocr-samples/`](ocr-samples/)에 있다. [`samples.csv`](ocr-samples/samples.csv)는 이미지 파일명, 정답 문장, 언어, 합성 변형을 정의한다. [`measure.py`](ocr-samples/measure.py)는 저장된 이미지로 OCR과 CER 표를 만들고, `--generate --font <Nanum Pen Script 글꼴 경로> --samples-dir <출력 폴더>`를 주면 manifest에 정의된 합성 이미지를 2300 × 240 px로 생성한 뒤 측정한다. `tilted` 변형은 2도 회전, `soft` 변형은 낮은 대비와 Gaussian blur를 적용한다. 실제 필기체 샘플도 `samples.csv`에 파일명과 정답을 기록하고 해당 이미지가 있는 폴더를 `--samples-dir`로 지정해 비교할 수 있다. 글꼴 파일은 저장소에 넣지 않았으므로 [Nanum Pen Script](https://github.com/google/fonts/tree/main/ofl/nanumpenscript) 파일 경로를 지정해야 한다. 두 OCR 엔진과 `kor`/`eng` traineddata가 설치되어 있어야 하며, EasyOCR 없이 Tesseract만 실행할 때는 `--tesseract-only`를 추가한다.
- 사용 글꼴의 SIL Open Font License 전문은 [`OFL.txt`](ocr-samples/OFL.txt)에 포함했다. 글꼴 파일 자체는 저장소에 추가하지 않았다.

## Results

| Sample | Ground truth | EasyOCR output | EasyOCR CER | Tesseract `kor+eng` output | Tesseract CER |
|---|---|---|---:|---|---:|
| [ko-01](ocr-samples/ko-01.png) | `오늘은 도서관에서 운영체제를 공부했다.` | `오늘은 도서관에서 운영제제들 공부하다:` | 4/21 (19.0%) | `오늘은 도서관에서 운영제제을 공부했다.` | 2/21 (9.5%) |
| [ko-02](ocr-samples/ko-02.png) | `파일을 저장하고 오류를 다시 확인했다.` | `파일블 저장하고 오류름 다시 확인하다:` | 4/21 (19.0%) | `파일을 저장하고 오류를 다시 확인했다.` | 0/21 (0.0%) |
| [ko-03](ocr-samples/ko-03.png) | `작은 메모도 날짜와 함께 기록해 둔다.` | `작은 메모도 날자와 함께 기록해 두다.` | 2/21 (9.5%) | `작은 메모도 날짜와 함께 기록해 둔다.` | 0/21 (0.0%) |
| [en-01](ocr-samples/en-01.png) | `Today I studied operating systems at the library.` | `Today Studied orerating Systews at the Iibrary:` | 8/49 (16.3%) | `Today \| Studied operating systems at the libvary.` | 3/49 (6.1%) |
| [en-02](ocr-samples/en-02.png) | `Save the file and check the error again.` | `Save the file and check the error again.` | 0/40 (0.0%) | `Save the file and check the evvor again.` | 2/40 (5.0%) |
| [en-03](ocr-samples/en-03.png) | `Keep short notes with the date.` | `kee? Short hotes with the date` | 5/31 (16.1%) | `Keep Short notes with the date.` | 1/31 (3.2%) |

| Language | EasyOCR (`ko+en`) | Tesseract (`kor+eng`) |
|---|---:|---:|
| Korean (3 samples) | 10/63 (15.9%) | 2/63 (3.2%) |
| English (3 samples) | 13/120 (10.8%) | 6/120 (5.0%) |
| **Overall (6 samples)** | **23/183 (12.6%)** | **8/183 (4.4%)** |

## Decision

CER은 낮을수록 오류가 적다는 뜻이다. 이 샘플 집합에서는 Tesseract의 전체 CER이 4.4%로 EasyOCR의 12.6%보다 낮아, 측정값만 비교하면 Tesseract가 더 적은 문자를 틀렸다.

다만 표본은 합성 글꼴 이미지 여섯 장뿐이며 실제 작성자의 필기체를 대표하지 않는다. 현재 비교 결과를 기준으로 프로젝트의 1차 OCR 구현 엔진은 CER이 더 낮은 Tesseract로 정하고, 실제 필기체 표본을 확보하면 같은 정답과 CER 절차로 다시 비교한다.
