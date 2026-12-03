# Data Format Specification

## 1. 목적

각 함수의 입력 및 반환 형식을 통일하여 Legibly의 이미지 전처리, 문자 영역 탐지, OCR, 텍스트 정리 기능을 하나의 파이프라인으로 연결한다.

본 문서는 PR #40, #32 및 OCR 구현을 기반으로 작성한 수정 제안이며, 팀원 합의 후 최종 확정한다.

## 2. 함수별 데이터 형식

| Function | Input | Output |
|---|---|---|
| `preprocess_image()` | `image_path: str`, `output_path: str` | `str` |
| `detect_text_regions()` | `image_path: str` | `list[dict]` |
| `recognize()` | `regions: list[dict]` | `list[dict]` |
| `clean_text()` | `words: list[dict]` | `list[list[dict]]` |
| `mark_uncertain()` | `lines: list[list[dict]]`, `threshold: float` | `tuple[str, list[dict]]` |
| `restore()` | `image_path: str`, `output_dir: str`, `threshold: float` | `dict` |

## 3. 이미지 데이터

- 입력 이미지 형식: JPG, JPEG, PNG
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

`recognize()`는 단어 단위의 OCR 결과를 반환한다.

```python
[
    {
        "text": "Hello",
        "bbox": [14, 24, 92, 56],
        "confidence": 0.95,
        "line": 0
    },
    {
        "text": "World",
        "bbox": [100, 24, 180, 56],
        "confidence": 0.45,
        "line": 0
    }
]
```

- `text`: 인식된 단어 (`str`)
- `bbox`: 입력 영역과 동일한 이미지 좌표계의 단어 좌표 (`list[int]`)
- `confidence`: 0~1 사이의 신뢰도 (`float`)
- `line`: 단어가 속한 탐지 영역의 인덱스 (`int`, 0부터 시작)
- 인식 결과는 읽기 순서를 유지한다.
- 인식된 단어가 없으면 빈 리스트를 반환한다.
- 하나의 OCR 영역에 여러 단어가 포함된 경우 단어별 좌표는 추정값일 수 있다.

## 6. 텍스트 정리 데이터

`clean_text()`는 OCR 단어 목록을 받아 줄과 문단 단위로 정리한다.

반환값 예시:

```python
[
    [
        {
            "text": "Hello",
            "bbox": [14, 24, 92, 56],
            "confidence": 0.95
        },
        {
            "text": "World",
            "bbox": [100, 24, 180, 56],
            "confidence": 0.45
        }
    ]
]
```

- 각 내부 리스트는 하나의 텍스트 줄을 의미한다.
- 빈 내부 리스트 `[]`는 문단 구분을 의미한다.
- 단어의 좌표를 기준으로 줄을 구성한다.
- OCR 결과의 `line` 필드는 정리 과정에서 제거한다.
- 불필요한 공백을 제거한다.
- 줄 끝에서 하이픈으로 분리된 단어를 연결한다.
- 연결된 단어는 두 단어 중 낮은 신뢰도와 첫 번째 단어의 좌표를 유지한다.
- 입력 데이터는 변경하지 않는다.

`format_text()`는 `clean_text()` 및 `mark_uncertain()`과 역할이 중복되므로 통합 파이프라인에서 별도로 호출하지 않는 방향을 제안한다.

## 7. 불확실 단어 데이터

`mark_uncertain()`은 `clean_text()`가 반환한 줄 목록과 신뢰도 임계값을 입력받는다.

- 입력: `lines: list[list[dict]]`, `threshold: float`
- 반환: `tuple[str, list[dict]]`
- threshold 기본값: 0.6 (팀원 합의 완료)
- CLI, `restore()`, `mark_uncertain()`의 기본값은 모두 0.6으로 통일한다.
- threshold 허용 범위: 0~1
- 신뢰도가 threshold보다 낮은 단어를 `[?단어?]` 형식으로 표시한다.
- 신뢰도가 threshold와 동일한 단어는 표시하지 않는다.
- 빈 내부 리스트는 빈 줄로 변환한다.

반환값 예시:

```python
(
    "Hello [?World?]",
    [
        {
            "line": 1,
            "text": "World",
            "confidence": 0.45,
            "bbox": [100, 24, 180, 56]
        }
    ]
)
```

불확실 단어 목록의 `line`은 최종 텍스트의 줄 번호이며 1부터 시작한다. 문단 구분을 위한 빈 줄도 줄 번호에 포함한다.

## 8. 최종 출력 형식 (제안)

통합 함수 `restore()`는 다음 결과물을 생성한다.

- `processed.png`: 보정된 이미지
- `result.txt`: 불확실 단어가 표시된 최종 텍스트
- `result.json`: OCR 결과 및 불확실 단어 정보

TXT 및 JSON 파일은 UTF-8 인코딩을 사용한다.

JSON 출력 예시:

```json
{
    "input_image": "note.jpg",
    "processed_image": "output/processed.png",
    "text": "Hello [?World?]",
    "threshold": 0.6,
    "results": [
        {
            "text": "Hello",
            "bbox": [14, 24, 92, 56],
            "confidence": 0.95,
            "line": 0
        },
        {
            "text": "World",
            "bbox": [100, 24, 180, 56],
            "confidence": 0.45,
            "line": 0
        }
    ],
    "uncertain": [
        {
            "line": 1,
            "text": "World",
            "confidence": 0.45,
            "bbox": [100, 24, 180, 56]
        }
    ]
}
```

- `results`: 정리 이전의 전체 OCR 단어 목록
- `uncertain`: 텍스트 정리 이후 신뢰도가 낮아 표시된 단어 목록
- `threshold`: 불확실 단어를 판단하는 신뢰도 임계값
- `text`: 불확실 단어 표시가 포함된 최종 문자열

`results`의 `line`은 0부터 시작하는 탐지 영역 인덱스이며, `uncertain`의 `line`은 1부터 시작하는 최종 텍스트 줄 번호이다.

## 9. 데이터 처리 순서 (제안)

1. `preprocess_image()`
2. `detect_text_regions()`
3. `recognize()`
4. `clean_text()`
5. `mark_uncertain()`
6. 결과 파일 저장

## 10. 최종 협의 사항

- 세부 이미지 필터 함수의 입력 및 반환 형식
- OCR 결과의 단어 단위 반환 형식
- `clean_text()`와 `mark_uncertain()`의 연결 방식
- `format_text()`의 별도 호출 제외 여부
- 최종 JSON 출력 구조

팀원 합의 후 데이터 형식을 확정하고 restore pipeline 및 CLI에 동일하게 반영한다.
