# Data Format Specification


## 1. 목적

각 함수의 입력 및 반환 형식을 통일하여 Legibly의 이미지 전처리, 문자 영역 탐지, OCR, 텍스트 정리 기능을 하나의 파이프라인으로 연결한다.

## 2. 함수별 데이터 형식

| Function | Input | Output |
|---|---|---|
| `preprocess_image()` | `image_path: str`, `output_path: str` | `str` |
| `detect_text_regions()` | `image_path: str` | `list[dict]` |
| `recognize()` | `regions: list[dict]` | `list[dict]` |
| `format_text()` | `results: list[dict]` | `str` |
| `clean_text()` | `text: str` | `str` |

## 3. 이미지 데이터

- 입력 이미지 형식: JPG, PNG
- 이미지 파일 경로: `str`
- 분할된 이미지 영역: `PIL.Image.Image`
- 원본 이미지 파일은 변경하지 않는다.

## 4. 텍스트 영역 데이터

`detect_text_regions()`의 반환값은 다음과 같은 형식을 사용한다.

```python
[
    {
        "image": cropped_image,
        "bbox": [10, 20, 200, 60]
    }
]
```

- `image`: 분할된 이미지 객체
- `bbox`: 이미지 영역의 픽셀 좌표
- 좌표 순서: `[left, top, right, bottom]`
- `right`와 `bottom`은 영역에 포함하지 않는다.
- 텍스트 영역은 위에서 아래 순서로 정렬한다.
- 탐지된 영역이 없으면 빈 리스트를 반환한다.

## 5. OCR 결과 데이터

`recognize()`의 반환값은 다음과 같은 형식을 사용한다.

```python
[
    {
        "text": "Hello",
        "bbox": [10, 20, 200, 60],
        "confidence": 0.95
    }
]
```

- `text`: 인식된 문자열 (`str`)
- `bbox`: 인식 영역의 좌표 (`list[int]`)
- `confidence`: 0~1 사이의 신뢰도 (`float`)
- 인식 결과는 읽기 순서를 유지한다.

## 6. 텍스트 데이터

- `format_text()`는 OCR 결과를 받아 문자열로 반환한다.
- `clean_text()`는 문자열을 받아 불필요한 공백과 줄바꿈을 정리한다.

## 7. 최종 출력 형식 (제안)

통합 함수 `restore()`는 다음 결과물을 생성하도록 설계한다.

- `processed.png`: 보정된 이미지
- `result.txt`: 최종 정리된 텍스트
- `result.json`: 인식 결과 및 신뢰도 정보

TXT 및 JSON 파일은 UTF-8 인코딩을 사용한다.

JSON 출력 예시:

```json
{
    "input_image": "note.jpg",
    "processed_image": "processed.png",
    "text": "Hello",
    "results": [
        {
            "text": "Hello",
            "bbox": [10, 20, 200, 60],
            "confidence": 0.95
        }
    ]
}
```

## 8. 데이터 처리 순서

`preprocess_image()` → `detect_text_regions()` → `recognize()` → `format_text()` → `clean_text()` → 결과 파일 저장

## 9. 추가 협의 사항

- 세부 이미지 필터 함수의 입력 및 반환 형식
- `mark_uncertain()`의 입력 및 반환 형식
- OCR 결과의 단어별 또는 줄별 반환 기준
- 신뢰도 임계값
- 최종 JSON 출력 구조

추가 협의 사항은 팀원들과 합의한 후 확정한다.
