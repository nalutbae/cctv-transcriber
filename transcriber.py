import os
import subprocess
import sys

def check_dependencies():
    """필수 의존성 확인"""
    dependencies = {
        'yt-dlp': 'yt-dlp',
        'ffmpeg': 'ffmpeg',
        'whisper': 'openai-whisper'
    }
    
    missing = []
    
    # yt-dlp 확인
    try:
        subprocess.run(['yt-dlp', '--version'], 
                      stdout=subprocess.DEVNULL, 
                      stderr=subprocess.DEVNULL, 
                      check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        missing.append('yt-dlp')
    
    # ffmpeg 확인
    try:
        subprocess.run(['ffmpeg', '-version'], 
                      stdout=subprocess.DEVNULL, 
                      stderr=subprocess.DEVNULL, 
                      check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        missing.append('ffmpeg')
    
    # whisper 확인
    try:
        import whisper
    except ImportError:
        missing.append('openai-whisper')
    
    if missing:
        print("❌ 다음 패키지가 설치되어 있지 않습니다:")
        for pkg in missing:
            print(f"   - {pkg}")
        print("\n설치 명령어:")
        if 'yt-dlp' in missing:
            print("   pip install yt-dlp")
        if 'openai-whisper' in missing:
            print("   pip install openai-whisper")
        if 'ffmpeg' in missing:
            print("   brew install ffmpeg  # macOS")
        sys.exit(1)
    
    print("✅ 모든 의존성이 설치되어 있습니다.\n")

def download_video(page_url, output_dir="output/videos"):
    """yt-dlp를 사용하여 비디오 다운로드"""
    os.makedirs(output_dir, exist_ok=True)
    
    output_path = os.path.join(output_dir, "%(title)s.%(ext)s")
    
    print("비디오 다운로드 중...")
    print(f"URL: {page_url}\n")
    
    command = [
        'yt-dlp',
        '--no-playlist',
        '--format', 'best',
        '--output', output_path,
        '--no-check-certificate',
        '--user-agent', 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)',
        page_url
    ]
    
    try:
        result = subprocess.run(command, check=True, capture_output=True, text=True)
        
        # 다운로드된 파일 경로 찾기
        for line in result.stdout.split('\n'):
            if 'Destination:' in line or 'already been downloaded' in line:
                # 파일 경로 추출
                import re
                match = re.search(r'(?:Destination:|already been downloaded): (.+)', line)
                if match:
                    downloaded_file = match.group(1).strip()
                    if os.path.exists(downloaded_file):
                        print(f"✅ 비디오 다운로드 완료: {downloaded_file}")
                        return downloaded_file
        
        # stdout에서 파일을 찾지 못한 경우 디렉토리에서 최신 파일 찾기
        files = [os.path.join(output_dir, f) for f in os.listdir(output_dir) 
                if f.endswith(('.mp4', '.mkv', '.webm'))]
        if files:
            latest_file = max(files, key=os.path.getctime)
            print(f"✅ 비디오 다운로드 완료: {latest_file}")
            return latest_file
        
        print("⚠️  다운로드된 파일을 찾을 수 없습니다.")
        return None
        
    except subprocess.CalledProcessError as e:
        print(f"❌ 비디오 다운로드 실패:")
        print(e.stderr)
        return None

def extract_audio(video_path, output_dir="output/audios"):
    """비디오에서 오디오 추출"""
    os.makedirs(output_dir, exist_ok=True)
    
    video_name = os.path.splitext(os.path.basename(video_path))[0]
    audio_path = os.path.join(output_dir, f"{video_name}.wav")
    
    print(f"\n오디오 추출 중...")
    
    command = [
        'ffmpeg',
        '-i', video_path,
        '-acodec', 'pcm_s16le',
        '-ar', '16000',
        '-ac', '1',
        audio_path,
        '-y'
    ]
    
    try:
        subprocess.run(command, 
                      check=True, 
                      stdout=subprocess.DEVNULL, 
                      stderr=subprocess.DEVNULL)
        print(f"✅ 오디오 추출 완료: {audio_path}")
        return audio_path
    except subprocess.CalledProcessError as e:
        print(f"❌ 오디오 추출 실패: {e}")
        return None

def transcribe_audio(audio_path, model_size="base", output_dir="output/transcripts"):
    """Whisper를 사용하여 음성을 텍스트로 변환"""
    os.makedirs(output_dir, exist_ok=True)
    
    try:
        import whisper
        
        print(f"\nWhisper 모델 로딩 중 (모델: {model_size})...")
        model = whisper.load_model(model_size)
        
        print("음성을 텍스트로 변환 중...")
        print("(중국어 비디오의 경우 시간이 다소 걸릴 수 있습니다)\n")
        
        result = model.transcribe(
            audio_path, 
            language="zh",
            verbose=True
        )
        
        # 결과 저장
        audio_name = os.path.splitext(os.path.basename(audio_path))[0]
        
        # 텍스트 파일 저장
        text_path = os.path.join(output_dir, f"{audio_name}.txt")
        with open(text_path, 'w', encoding='utf-8') as f:
            f.write(result['text'])
        
        # SRT 자막 파일 저장
        srt_path = os.path.join(output_dir, f"{audio_name}.srt")
        write_srt(result['segments'], srt_path)
        
        print(f"\n✅ 텍스트 파일 저장: {text_path}")
        print(f"✅ 자막 파일 저장: {srt_path}")
        
        return result['text'], text_path, srt_path
        
    except Exception as e:
        print(f"❌ 음성 인식 실패: {e}")
        import traceback
        traceback.print_exc()
        return None, None, None

def write_srt(segments, output_path):
    """SRT 자막 파일 생성"""
    with open(output_path, 'w', encoding='utf-8') as f:
        for i, segment in enumerate(segments, start=1):
            start = format_timestamp(segment['start'])
            end = format_timestamp(segment['end'])
            text = segment['text'].strip()
            
            f.write(f"{i}\n")
            f.write(f"{start} --> {end}\n")
            f.write(f"{text}\n\n")

def format_timestamp(seconds):
    """초를 SRT 타임스탬프 형식으로 변환"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

def main():
    print("=" * 60)
    print("CCTV 비디오 다운로드 및 음성 텍스트 추출")
    print("=" * 60)
    print()
    
    # 의존성 확인
    check_dependencies()
    
    # 사용자 설정
    page_url = "https://tv.cctv.com/2026/01/02/VIDENPwFWsLm2mLhbAXxdlTo260102.shtml"
    
    # 사용할 Whisper 모델 크기
    # tiny, base, small, medium, large 중 선택
    # base: 균형잡힌 속도와 정확도 (권장)
    # large: 가장 정확하지만 느림 (GPU 권장)
    model_size = "base"
    
    print("=" * 60)
    print("1단계: 비디오 다운로드")
    print("=" * 60)
    video_path = download_video(page_url)
    
    if not video_path:
        print("\n비디오 다운로드에 실패했습니다.")
        return
    
    print("\n" + "=" * 60)
    print("2단계: 오디오 추출")
    print("=" * 60)
    audio_path = extract_audio(video_path)
    
    if not audio_path:
        print("\n오디오 추출에 실패했습니다.")
        return
    
    print("\n" + "=" * 60)
    print("3단계: 음성-텍스트 변환")
    print("=" * 60)
    transcript, text_path, srt_path = transcribe_audio(audio_path, model_size)
    
    if transcript:
        print("\n" + "=" * 60)
        print("✅ 모든 작업 완료!")
        print("=" * 60)
        print(f"\n📹 비디오: {video_path}")
        print(f"🎵 오디오: {audio_path}")
        print(f"📝 텍스트: {text_path}")
        print(f"📄 자막: {srt_path}")
        
        print("\n" + "-" * 60)
        print("추출된 텍스트 미리보기:")
        print("-" * 60)
        preview_length = 500
        if len(transcript) > preview_length:
            print(transcript[:preview_length] + "...")
        else:
            print(transcript)
        print("-" * 60)
        
        print(f"\n전체 내용은 다음 파일에서 확인하세요: {text_path}")
    else:
        print("\n❌ 음성 인식에 실패했습니다.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n작업이 사용자에 의해 중단되었습니다.")
    except Exception as e:
        print(f"\n❌ 예상치 못한 오류가 발생했습니다: {e}")
        import traceback
        traceback.print_exc()