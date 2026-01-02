# CCTV 비디오 음성 추출 프로젝트

중국 CCTV 인터뷰 비디오를 다운로드하고 음성을 텍스트로 추출하는 프로그램입니다.

## 주요 기능

- 🎥 CCTV 비디오 자동 다운로드
- 🎵 고품질 오디오 추출
- 👥 AI 기반 화자 분리 (pyannote.audio)
- 🌐 **화자별 언어 자동 감지** (중국어/한국어 구분)
- 📝 정확한 음성-텍스트 변환 (OpenAI Whisper)
- 📄 다양한 출력 형식 (TXT, JSON, SRT 자막)

## 언어 감지 개선사항

이 버전에서는 다음과 같은 개선이 적용되었습니다:

1. **화자별 개별 언어 감지**: 각 화자의 음성을 별도로 분석하여 언어를 감지
2. **향상된 Whisper 설정**: 더 정확한 언어 감지를 위한 최적화된 파라미터
3. **언어 정보 표시**: 출력 파일에 화자별 감지된 언어 정보 포함

## 설치 방법

1. 저장소 클론

```bash
git clone <repository-url>
cd cctv-transcriber
```

2. 가상환경 설정

```bash
python -m venv venv
source venv/bin/activate
```

3. 패키지 설치

```bash
pip install -r requirements.txt
brew install ffmpeg
```

4. Hugging Face 토큰 설정 (화자 분리용)

```bash
# https://huggingface.co/settings/tokens 에서 토큰 생성 후
export HF_TOKEN=your_token_here
```

## 사용 방법

```bash
python transcriber.py
```

### 출력 파일

- `output/transcripts/[비디오명].txt`: 화자별 언어 정보가 포함된 텍스트
- `output/transcripts/[비디오명].json`: 상세한 분석 결과 (세그먼트, 화자, 언어 정보)
- `output/transcripts/[비디오명].srt`: 화자 및 언어 정보가 포함된 자막 파일

### 작업 종료 후 가상 환경 비활성화

```bash
deactivate
```

## 요구사항

- Python 3.8+
- ffmpeg
- 충분한 디스크 공간 (비디오 다운로드용)
- Hugging Face 계정 및 토큰 (화자 분리용)

## 문제 해결

### 모든 텍스트가 중국어로 나오는 경우

이 문제는 다음과 같이 해결되었습니다:

1. **화자별 언어 감지**: 각 화자의 음성을 개별적으로 분석
2. **모델 크기 조정**: `small` 모델 사용으로 다국어 감지 정확도 향상
3. **최적화된 설정**: 언어 감지를 위한 Whisper 파라미터 튜닝

### 화자 분리가 안 되는 경우

- HF_TOKEN 환경변수가 올바르게 설정되었는지 확인
- 인터넷 연결 상태 확인 (모델 다운로드 필요)
- 화자 분리 없이도 세그먼트별 구분은 가능합니다
