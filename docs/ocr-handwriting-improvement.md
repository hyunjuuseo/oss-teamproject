# OCR 성능 변화: Tesseract → 한글 손글씨 모델

PR #79(이슈 #76)에서 `recognize()`의 엔진을 Tesseract(`kor+eng`)에서 RapidOCR + [korean-handwriting-rec](https://huggingface.co/Rebeccaaaaaaaa/korean-handwriting-rec)(AI Hub 손글씨로 학습한 PP-OCRv5)로 바꿨다. 이 문서는 바꾸기 전과 후의 문자 오류율(CER)을 정리한다. CER은 낮을수록 좋다.

## 요약

| 측정 대상 | Tesseract `kor+eng` | 현재 엔진 | 결과 |
|---|---:|---:|---|
| 실제 손글씨 사진: 노트 | 99.6% | **13.0%** | 크게 좋아짐 |
| 실제 손글씨 사진: 추모 글 | 93.5% | **8.7%** | 크게 좋아짐 |
| 합성 글꼴 샘플, 한글 3장 (띄어쓰기 제외) | 2/51 (3.9%) | **1/51 (2.0%)** | 비슷함 |
| 합성 글꼴 샘플, 한글 3장 (띄어쓰기 포함) | **2/63 (3.2%)** | 12/63 (19.0%) | 띄어쓰기에서 나빠짐 |
| 합성 글꼴 샘플, 영어 3장 (띄어쓰기 포함) | **6/120 (5.0%)** | 29/120 (24.2%) | 나빠짐 |

- **실제 손글씨에서는 크게 좋아졌다.** Tesseract는 실제 손글씨 사진을 거의 읽지 못했다(CER 93~99%). 현재 엔진은 같은 사진에서 9~13%다.
- **글꼴로 만든 깔끔한 샘플에서는 Tesseract가 더 낫다.** 이 샘플은 인쇄체에 가까워 Tesseract가 원래 잘 읽는다. 현재 엔진은 한글 글자 자체는 거의 다 맞히지만 띄어쓰기를 자주 빠뜨리고, 영어는 글자도 더 틀린다.

## 1. 실제 손글씨 사진 (PR #79에서 측정)

줄 분할(#74)과 다시 자르기(#75)를 거친 뒤 `recognize()`를 실행한 결과다. CER은 띄어쓰기를 빼고 셌다.

| 사진 | Tesseract `kor+eng` | 현재 엔진 |
|---|---:|---:|
| 노트 | 99.6% | 13.0% |
| 추모 글 | 93.5% | 8.7% |
| 교정 후기 | — | 13.0% |
| 줄선 노트 | — | 18.9% |

> 이 사진 4장은 개인 사진이라 저장소에 올리지 않았다. 그래서 이 표는 저장소만으로 다시 재현할 수 없다. 교정 후기와 줄선 노트는 PR #79에서 Tesseract 값을 기록하지 않았다.

같은 PR에서 다른 무료 엔진도 비교했다. EasyOCR은 CER 31~39%였고, TrOCR 2종과 기본 PP-OCRv5 korean 모델보다 현재 모델이 가장 고르게 좋았다.

## 2. 저장소의 합성 샘플 6장 (2026-12-13 재측정)

`docs/ocr-samples/`의 Nanum Pen Script 글꼴 샘플이다([OCR engine comparison](ocr-engine-comparison.md)과 같은 이미지와 정답). 각 이미지를 한 줄로 넣었다.

| 샘플 | 정답 | Tesseract 출력 | Tesseract CER | 현재 엔진 출력 | 현재 엔진 CER | 현재 엔진 CER (띄어쓰기 제외) |
|---|---|---|---:|---|---:|---:|
| ko-01 | `오늘은 도서관에서 운영체제를 공부했다.` | `오늘은 도서관에서 운영제제을 공부했다.` | 2/21 | `오늘은도서관에서운영체제를 공부했다.` | 2/21 | 0/18 |
| ko-02 | `파일을 저장하고 오류를 다시 확인했다.` | `파일을 저장하고 오류를 다시 확인했다.` | 0/21 | `파일을저장하고오류를다시확인했다.` | 4/21 | 0/17 |
| ko-03 | `작은 메모도 날짜와 함께 기록해 둔다.` | `작은 메모도 날짜와 함께 기록해 둔다.` | 0/21 | `작은메포도날짜와함께기록해둔다.` | 6/21 | 1/16 |
| en-01 | `Today I studied operating systems at the library.` | `Today \| Studied operating systems at the libvary.` | 3/49 | `Todaylstudiedoperatinsystemsathelibrary.` | 10/49 | 3/42 |
| en-02 | `Save the file and check the error again.` | `Save the file and check the evvor again.` | 2/40 | `savethefileandchecktherroragain.` | 9/40 | 2/33 |
| en-03 | `Keep short notes with the date.` | `Keep Short notes with the date.` | 1/31 | `kepshortmoteswithedate.` | 10/31 | 5/26 |
| **전체** | | | **8/183 (4.4%)** | | **41/183 (22.4%)** | **11/152 (7.2%)** |

Tesseract의 띄어쓰기 제외 CER은 8/152 (5.3%)다. Tesseract 열은 2026-12-10에 측정한 [OCR engine comparison](ocr-engine-comparison.md)의 값과 같다.

### 측정 환경

- 날짜: 2026-12-13, Ubuntu 24.04 (WSL), Python 3.12.3, CPU
- 코드: `main` 894544a
- Tesseract 5.5.4 (tesserocr 2.13.0), `kor+eng`, PSM 7
- 현재 엔진: rapidocr 3.10.1, onnxruntime 1.32.0, korean-handwriting-rec revision `5daa70e`

### 재현 방법

```bash
python docs/ocr-samples/measure.py --tesseract-only   # Tesseract 열
python docs/ocr-samples/measure_recognize.py          # 현재 엔진 열 (legibly-ocr[ocr] 필요)
```

## 남은 약점

1. **띄어쓰기**: 합성 샘플 오류의 대부분이 빠진 띄어쓰기다(41개 중 약 30개는 띄어쓰기를 빼면 사라진다). 단어는 글자 사이 간격으로 나누는데, 간격이 좁은 글씨에서는 단어가 붙어 나온다.
2. **영어**: 학습 데이터가 한글 손글씨라 영어는 글자 오류도 Tesseract보다 많다.
3. **평가 사진 부족**: 실제 손글씨 비교는 사진 2장(Tesseract 값이 있는 것)뿐이다. 공개할 수 있는 실제 손글씨 샘플을 저장소에 모으면 같은 절차로 다시 비교할 수 있다.

Tesseract 추가 학습(#89)과 비교하려면 위 표의 같은 샘플과 같은 CER 계산으로 측정해야 한다. 이때 학습에 쓴 데이터는 평가에 쓰지 않는다.
