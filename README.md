# CCTV 비디오 음성 추출 프로젝트

중국 CCTV 인터뷰 비디오를 다운로드하고 음성을 텍스트로 추출하는 프로그램입니다.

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

## 사용 방법

```bash
python transcriber.py
```

### 작업 종료 후 가상 환경 비활성화

```bash
deactivate
```

## 요구사항

- Python 3.8+
- ffmpeg
- 충분한 디스크 공간 (비디오 다운로드용)
