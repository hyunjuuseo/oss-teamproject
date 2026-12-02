# OCR Engine Comparison: EasyOCR vs Tesseract

## Overview

이 문서는 한글과 영어 손글씨를 인식하기 위한 EasyOCR와 Tesseract의 예비 기능 비교다. 저장소에는 비교용 손글씨 샘플과 엔진 출력이 없어 정확도 비교는 아직 수행되지 않았다. 따라서 아래 내용은 측정 결과가 아니며, 정확도를 근거로 엔진을 선택하지 않는다.

## Comparison Criteria

- 한글 및 영어 손글씨의 문자 오류율(CER)
- 글씨체와 글자 간격에 따른 인식 안정성
- 단어별 텍스트, 신뢰도, 위치 정보를 얻을 수 있는지
- Python 프로젝트와 연동하는 데 필요한 설정

## Accuracy Measurements

동일한 샘플 이미지를 두 엔진에 입력한 뒤, 사람이 확인한 정답 텍스트와 출력 결과를 기록해야 한다. CER은 `(대치 + 삭제 + 삽입 글자 수) / 정답 글자 수`로 계산한다.

| Sample | Language | Ground truth | EasyOCR output / CER | Tesseract output / CER |
|---|---|---|---|---|
| Not measured | Korean | Not recorded | Not measured | Not measured |
| Not measured | English | Not recorded | Not measured | Not measured |

정확도 비교를 완료하려면 이 표에 샘플 이미지, 정답 텍스트, 각 엔진의 원본 출력과 CER를 추가해야 한다. 측정하지 않은 결과를 추정해 채우지 않는다.

## Feature Comparison

### EasyOCR

- 한국어와 영어 모델을 함께 사용할 수 있다.
- 텍스트 탐지와 인식을 수행하며, 인식 결과에 신뢰도와 좌표를 제공한다.
- Python 패키지로 호출할 수 있다. 첫 사용 시 모델 다운로드가 필요하다.

### Tesseract

- 한국어와 영어 언어 데이터를 사용할 수 있다.
- 단어별 텍스트, 위치, 신뢰도 정보를 출력할 수 있으며 Python에서 사용하려면 Tesseract 실행 파일과 언어 데이터를 별도로 준비해야 한다.
- 페이지 분할 설정과 전처리에 따라 결과가 달라질 수 있다.

## Preliminary Decision

정확도 측정 전 단계에서는 EasyOCR를 우선 후보로 둔다. 단어별 좌표와 신뢰도 정보를 제공하고 Python 프로젝트에 직접 연결할 수 있기 때문이다. 이는 손글씨 정확도가 더 높다는 결론은 아니다. 동일한 한글·영어 손글씨 샘플의 CER를 측정한 뒤 최종 엔진을 결정한다.

## Conclusion

현재 확인된 차이는 기능과 연동 방식에 한정된다. 실제 샘플의 정답 텍스트와 양쪽 엔진 출력이 기록될 때까지 어느 엔진이 더 정확한지 결론내릴 수 없다.
