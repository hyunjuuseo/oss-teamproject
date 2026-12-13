# Tesseract 한국어 OCR 추가 학습 인계

## 1. 작업 목적
기존 Tesseract 한국어 모델을 손글씨 데이터로 추가 학습하여 OCR 성능을 개선하는 작업입니다.

## 2. 완료한 작업
- 기존 한국어 모델 확보 및 LSTM 추출
- AI Hub 손글씨 OCR 데이터 전처리
- 이미지와 정답 텍스트 5,000쌍 준비
- 전처리 코드 추가: `scripts/prepare_tesseract_data.py`

## 3. 전처리 코드 실행 방법
1. AI Hub 손글씨 OCR 데이터 신청 및 다운로드
2. 데이터 압축 해제
3. `scripts/prepare_tesseract_data.py`의 데이터 경로를 본인 환경에 맞게 수정
4. 필요한 라이브러리 설치

\`\`\`bash
pip install pillow
python scripts/prepare_tesseract_data.py
\`\`\`

## 4. 남은 작업
- [ ] Tesseract 학습용 `.lstmf` 파일 생성
- [ ] 기존 모델 기반 추가 학습
- [ ] 학습 전후 OCR 성능 비교
- [ ] 최종 모델을 프로젝트 OCR 함수에 연결

## 5. 주의사항
- 사용 데이터는 AI Hub Validation 데이터입니다.
- 학습에 사용하면 독립적인 검증 데이터로 활용하기 어렵습니다.
- 데이터 이용 및 재배포 조건을 확인해야 합니다.
