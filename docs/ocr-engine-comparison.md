# OCR Engine Comparison: EasyOCR vs Tesseract

## Experiment

EasyOCR와 Tesseract를 같은 한글·영어 필기체 이미지 6장에 실행하고, 원문과 출력의 문자 오류율(CER)을 비교했다. 샘플은 [Nanum Pen Script](https://github.com/google/fonts/tree/main/ofl/nanumpenscript) 필기체 글꼴로 만든 합성 이미지다. 같은 글꼴 기반의 제한된 실험이므로 실제 작성자 필기체 전체의 성능을 대표하지는 않는다.

### Execution environment

- Measurement date: 2026-12-10
- Python: 3.13.9
- OS: macOS arm64
- Tesseract: 5.5.5
- tesserocr: 2.13.0
- Tesseract language configuration: `kor+eng`
- Tesseract page segmentation mode: `PSM.SINGLE_LINE` (PSM 7)
- EasyOCR: 1.7.2
- EasyOCR language configuration: `ko`, `en`
- EasyOCR device: CPU
- Tesseract traineddata: `eng.traineddata` and `kor.traineddata`
- SHA256 hashes of both Tesseract traineddata files were verified against the previously recorded values.

## Results

| Sample | Ground truth | EasyOCR output | EasyOCR CER | Tesseract `kor+eng` output | Tesseract CER |
|---|---|---|---:|---|---:|
| ko-01 | `오늘은 도서관에서 운영체제를 공부했다.` | `오늘은 도서관에서 운영제제들 공부하다.` | 3/21 (14.3%) | `오늘은 도서관에서 운영제제을 공부했다.` | 2/21 (9.5%) |
| ko-02 | `파일을 저장하고 오류를 다시 확인했다.` | `파일블 저장하고 오류름 다시 확인하다:` | 4/21 (19.0%) | `파일을 저장하고 오류를 다시 확인했다.` | 0/21 (0.0%) |
| ko-03 | `작은 메모도 날짜와 함께 기록해 둔다.` | `작은 메모도 날자와 함께 기록해 두다.` | 2/21 (9.5%) | `작은 메모도 날짜와 함께 기록해 둔다.` | 0/21 (0.0%) |
| en-01 | `Today I studied operating systems at the library.` | `Today Studied orerating Systews at the Iibrary:` | 8/49 (16.3%) | `Today \| Studied operating systems at the libvary.` | 3/49 (6.1%) |
| en-02 | `Save the file and check the error again.` | `Save the file and check the error again.` | 0/40 (0.0%) | `Save the file and check the evvor again.` | 2/40 (5.0%) |
| en-03 | `Keep short notes with the date.` | `kee? Short hotes with the date` | 5/31 (16.1%) | `Keep Short notes with the date.` | 1/31 (3.2%) |

### Summary by language

| Language | EasyOCR (`ko+en`) | Tesseract (`kor+eng`) |
|---|---:|---:|
| Korean (3 samples) | 9/63 (14.3%) | 2/63 (3.2%) |
| English (3 samples) | 13/120 (10.8%) | 6/120 (5.0%) |
| **Overall (6 samples)** | **22/183 (12.0%)** | **8/183 (4.4%)** |

## Decision

CER은 낮을수록 오류가 적다는 뜻이다. 이 샘플 집합에서는 Tesseract의 전체 CER이 4.4%로 EasyOCR의 12.0%보다 낮아, 측정값만 비교하면 Tesseract가 더 적은 문자를 틀렸다.
다만 표본은 합성 글꼴 이미지 여섯 장뿐이며 실제 작성자의 필기체를 대표하지 않는다. 현재 비교 결과를 기준으로 프로젝트의 1차 OCR 구현 엔진은 CER이 더 낮은 Tesseract로 정하고, 실제 필기체 표본을 확보하면 같은 정답과 CER 절차로 다시 비교한다.

> **업데이트 (2026-12-13):** 실제 손글씨 사진에서는 Tesseract의 CER이 93~99%로 높아, PR #79(#76)에서 엔진을 한글 손글씨 모델(korean-handwriting-rec)로 바꿨다.
> 바꾸기 전과 후의 비교는 [OCR handwriting improvement](ocr-handwriting-improvement.md)에 있다.
