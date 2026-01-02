import os
import subprocess
import sys
import json

def check_dependencies():
    """필수 의존성 확인"""
    dependencies = {
        'yt-dlp': 'yt-dlp',
        'ffmpeg': 'ffmpeg',
        'whisper': 'openai-whisper',
        'pyannote.audio': 'pyannote-audio'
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
    
    # pyannote.audio 확인 (화자 분리용)
    try:
        import pyannote.audio
    except ImportError:
        missing.append('pyannote-audio')
    
    if missing:
        print("❌ 다음 패키지가 설치되어 있지 않습니다:")
        for pkg in missing:
            print(f"   - {pkg}")
        print("\n설치 명령어:")
        if 'yt-dlp' in missing:
            print("   pip install yt-dlp")
        if 'openai-whisper' in missing:
            print("   pip install openai-whisper")
        if 'pyannote-audio' in missing:
            print("   pip install pyannote-audio")
        if 'ffmpeg' in missing:
            print("   brew install ffmpeg  # macOS")
        
        if 'pyannote-audio' in missing:
            print("\n⚠️  pyannote-audio 사용을 위해 Hugging Face 토큰이 필요합니다.")
            print("   1. https://huggingface.co/settings/tokens 에서 토큰 생성")
            print("   2. 환경변수 설정: export HF_TOKEN=your_token_here")
        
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

def perform_speaker_diarization(audio_path):
    """화자 분리 수행"""
    try:
        from pyannote.audio import Pipeline
        
        print("\n화자 분리 수행 중...")
        print("(처음 실행 시 모델 다운로드로 시간이 걸릴 수 있습니다)")
        
        # Hugging Face 토큰 확인
        hf_token = os.getenv('HF_TOKEN')
        if not hf_token:
            print("⚠️  HF_TOKEN 환경변수가 설정되지 않았습니다.")
            print("   화자 분리 없이 진행합니다.")
            return None
        
        # 화자 분리 파이프라인 로드
        pipeline = Pipeline.from_pretrained(
            "pyannote/speaker-diarization-3.1",
            use_auth_token=hf_token
        )
        
        # 화자 분리 수행
        diarization = pipeline(audio_path)
        
        # 결과를 리스트로 변환
        speaker_segments = []
        for turn, _, speaker in diarization.itertracks(yield_label=True):
            speaker_segments.append({
                'start': turn.start,
                'end': turn.end,
                'speaker': speaker
            })
        
        print(f"✅ 화자 분리 완료: {len(set([s['speaker'] for s in speaker_segments]))}명의 화자 감지")
        return speaker_segments
        
    except ImportError:
        print("⚠️  pyannote.audio가 설치되지 않았습니다.")
        print("   화자 분리 없이 진행합니다.")
        return None
    except Exception as e:
        print(f"⚠️  화자 분리 중 오류 발생: {e}")
        print("   화자 분리 없이 진행합니다.")
        return None

def transcribe_audio_with_speakers(audio_path, model_size="base", output_dir="output/transcripts"):
    """Whisper로 음성 인식 + 화자 분리 + 화자별 언어 감지"""
    os.makedirs(output_dir, exist_ok=True)
    
    try:
        import whisper
        
        print(f"\nWhisper 모델 로딩 중 (모델: {model_size})...")
        # CPU에서 FP16 경고를 피하기 위해 device 명시적 설정
        import torch
        device = "cuda" if torch.cuda.is_available() else "cpu"
        model = whisper.load_model(model_size, device=device)
        
        if device == "cpu":
            print("⚠️  CPU 모드로 실행 중 - GPU가 있다면 CUDA 설치를 권장합니다.")
        
        # 화자 분리 수행
        speaker_segments = perform_speaker_diarization(audio_path)
        
        print("\n음성을 텍스트로 변환 중...")
        print("(화자별 언어 자동 감지 모드 - 중국어와 한국어 자동 인식)")
        print("(시간이 다소 걸릴 수 있습니다)\n")
        
        if speaker_segments:
            # 화자별로 오디오 분할하여 각각 언어 감지 및 전사
            result_segments, speaker_languages = transcribe_by_speakers(
                audio_path, model, speaker_segments
            )
        else:
            # 화자 분리 없이 세그먼트별 언어 감지
            print("화자 분리 없이 세그먼트별 언어 감지 진행...")
            result_segments, speaker_languages = transcribe_by_segments(
                audio_path, model
            )
        
        audio_name = os.path.splitext(os.path.basename(audio_path))[0]
        
        # 화자 정보와 결합
        if speaker_segments:
            formatted_transcript = format_transcript_with_speakers_and_languages(
                result_segments, 
                speaker_segments,
                speaker_languages
            )
        else:
            # 세그먼트별 언어 정보 포함
            formatted_transcript = format_transcript_with_segments_and_languages(
                result_segments,
                speaker_languages
            )
        
        # 텍스트 파일 저장
        text_path = os.path.join(output_dir, f"{audio_name}.txt")
        with open(text_path, 'w', encoding='utf-8') as f:
            f.write(formatted_transcript)
        
        # JSON 파일 저장 (상세 정보 포함)
        json_path = os.path.join(output_dir, f"{audio_name}.json")
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump({
                'segments': result_segments,
                'speaker_segments': speaker_segments,
                'speaker_languages': speaker_languages,
                'detected_languages': list(speaker_languages.values())
            }, f, ensure_ascii=False, indent=2)
        
        # SRT 자막 파일 저장
        srt_path = os.path.join(output_dir, f"{audio_name}.srt")
        write_srt_with_languages(result_segments, srt_path, speaker_segments, speaker_languages)
        
        print(f"\n✅ 텍스트 파일 저장: {text_path}")
        print(f"✅ JSON 파일 저장: {json_path}")
        print(f"✅ 자막 파일 저장: {srt_path}")
        
        # 감지된 언어 정보 출력
        print(f"\n🌐 감지된 언어:")
        for speaker, language in speaker_languages.items():
            lang_name = get_language_name(language)
            print(f"   {speaker}: {lang_name} ({language})")
        
        return formatted_transcript, text_path, json_path, srt_path
        
    except Exception as e:
        print(f"❌ 음성 인식 실패: {e}")
        import traceback
        traceback.print_exc()
        return None, None, None, None

def transcribe_by_segments(audio_path, model, segment_duration=15):
    """세그먼트별로 오디오를 분할하여 언어 감지 및 전사 (개선된 버전)"""
    import tempfile
    import subprocess
    
    # 먼저 전체 오디오 길이 확인
    try:
        result = subprocess.run([
            'ffprobe', '-v', 'quiet', '-show_entries', 'format=duration',
            '-of', 'csv=p=0', audio_path
        ], capture_output=True, text=True, check=True)
        total_duration = float(result.stdout.strip())
    except:
        print("⚠️ 오디오 길이 확인 실패, 전체 파일로 처리합니다.")
        result = model.transcribe(audio_path, task='transcribe', verbose=False, fp16=False)
        # 자동 감지 결과를 한글 비율로 재검증
        full_text = ' '.join([seg['text'] for seg in result['segments']])
        corrected_lang = verify_language_by_text(full_text)
        return result['segments'], {'전체': corrected_lang}
    
    print(f"총 {total_duration:.1f}초 오디오를 {segment_duration}초 단위로 분할하여 처리...")
    
    all_segments = []
    segment_languages = {}
    
    # 세그먼트별로 처리
    segment_count = int(total_duration / segment_duration) + 1
    
    for i in range(segment_count):
        start_time = i * segment_duration
        end_time = min((i + 1) * segment_duration, total_duration)
        
        if end_time - start_time < 5:  # 5초 미만은 건너뛰기
            continue
            
        segment_name = f"세그먼트_{i+1}"
        print(f"\n🎵 {segment_name} ({start_time:.1f}s - {end_time:.1f}s) 처리 중...")
        
        # 세그먼트 오디오 추출
        temp_audio_path = extract_audio_segment(audio_path, start_time, end_time)
        
        if temp_audio_path:
            try:
                # 자동 감지로 전사
                result = model.transcribe(
                    temp_audio_path,
                    task='transcribe',
                    verbose=False,
                    word_timestamps=True,
                    fp16=False
                )
                
                # 텍스트 기반으로 언어 재검증
                full_text = ' '.join([seg['text'] for seg in result['segments']])
                detected_language = verify_language_by_text(full_text)
                
                # 재검증 결과가 다르면 해당 언어로 재전사
                whisper_lang = result.get('language', 'unknown')
                if detected_language != whisper_lang and detected_language in ['ko', 'zh']:
                    print(f"   언어 재검증: {whisper_lang} → {detected_language}, 재전사 중...")
                    result = model.transcribe(
                        temp_audio_path,
                        language=detected_language,
                        task='transcribe',
                        verbose=False,
                        word_timestamps=True,
                        fp16=False
                    )
                
                segment_languages[segment_name] = detected_language
                
                lang_name = get_language_name(detected_language)
                print(f"   최종 언어: {lang_name} ({detected_language})")
                
                # 타임스탬프를 원본 시간에 맞춰 조정
                for segment in result['segments']:
                    segment['start'] += start_time
                    segment['end'] += start_time
                    if 'words' in segment:
                        for word in segment['words']:
                            word['start'] += start_time
                            word['end'] += start_time
                
                all_segments.extend(result['segments'])
                
            except Exception as e:
                print(f"   ⚠️ {segment_name} 처리 중 오류: {e}")
                segment_languages[segment_name] = 'unknown'
            finally:
                # 임시 파일 삭제
                if os.path.exists(temp_audio_path):
                    os.remove(temp_audio_path)
    
    # 시간순으로 정렬
    all_segments.sort(key=lambda x: x['start'])
    
    return all_segments, segment_languages

def verify_language_by_text(text):
    """텍스트 기반 언어 검증"""
    import re
    
    if not text:
        return 'unknown'
    
    # 한글 비율 계산
    korean_chars = len(re.findall(r'[가-힣]', text))
    korean_ratio = korean_chars / len(text)
    
    # 한자 비율 계산
    chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
    chinese_ratio = chinese_chars / len(text)
    
    print(f"   텍스트 분석: 한글 {korean_ratio:.1%}, 한자 {chinese_ratio:.1%}")
    
    # 한글이 30% 이상이면 한국어
    if korean_ratio >= 0.3:
        return 'ko'
    # 한자가 70% 이상이면 중국어
    elif chinese_ratio >= 0.7:
        return 'zh'
    # 한글이 더 많으면 한국어
    elif korean_ratio > chinese_ratio:
        return 'ko'
    # 한자가 더 많으면 중국어
    elif chinese_ratio > korean_ratio:
        return 'zh'
    else:
        return 'unknown'

def extract_audio_segment(audio_path, start_time, end_time):
    """특정 시간 구간의 오디오 추출"""
    import tempfile
    
    try:
        # 임시 파일 생성
        temp_fd, temp_path = tempfile.mkstemp(suffix='.wav')
        os.close(temp_fd)
        
        # ffmpeg로 세그먼트 추출
        command = [
            'ffmpeg',
            '-i', audio_path,
            '-ss', str(start_time),
            '-t', str(end_time - start_time),
            '-acodec', 'pcm_s16le',
            '-ar', '16000',
            '-ac', '1',
            temp_path,
            '-y'
        ]
        
        subprocess.run(command, 
                      check=True, 
                      stdout=subprocess.DEVNULL, 
                      stderr=subprocess.DEVNULL)
        
        return temp_path
        
    except Exception as e:
        print(f"   ⚠️ 오디오 세그먼트 추출 실패: {e}")
        return None

def detect_language_from_text(text):
    """텍스트 기반 언어 감지 (한국어/중국어 구분)"""
    import re
    
    # 한국어 특징: 한글 문자
    korean_chars = re.findall(r'[가-힣]', text)
    korean_ratio = len(korean_chars) / len(text) if text else 0
    
    # 중국어 특징: 한자 문자 (한국어 한자 제외)
    chinese_chars = re.findall(r'[\u4e00-\u9fff]', text)
    chinese_ratio = len(chinese_chars) / len(text) if text else 0
    
    # 언어 판단 로직
    if korean_ratio > 0.3:  # 한글이 30% 이상
        return 'ko'
    elif chinese_ratio > 0.3:  # 한자가 30% 이상
        return 'zh'
    elif korean_ratio > chinese_ratio:
        return 'ko'
    elif chinese_ratio > korean_ratio:
        return 'zh'
    else:
        return 'unknown'

def transcribe_with_language_detection(model, audio_path, language_hint=None):
    """언어 힌트를 사용한 전사 및 후처리 언어 감지"""
    
    print("   다중 언어 모드로 전사 시도 중...")
    
    # 1. 한국어로 먼저 시도
    try:
        print("   한국어 모드 시도...")
        result_ko = model.transcribe(
            audio_path,
            language='ko',
            task='transcribe',
            verbose=False,
            word_timestamps=True,
            temperature=0.0,
            condition_on_previous_text=False,
            fp16=False  # CPU에서 FP16 경고 방지
        )
        
        full_text_ko = ' '.join([seg['text'] for seg in result_ko['segments']])
        korean_confidence = calculate_korean_confidence(full_text_ko)
        print(f"   한국어 신뢰도: {korean_confidence:.2%}")
        
    except Exception as e:
        print(f"   한국어 전사 실패: {e}")
        result_ko = None
        korean_confidence = 0.0
    
    # 2. 중국어로 시도
    try:
        print("   중국어 모드 시도...")
        result_zh = model.transcribe(
            audio_path,
            language='zh',
            task='transcribe',
            verbose=False,
            word_timestamps=True,
            temperature=0.0,
            condition_on_previous_text=False,
            fp16=False  # CPU에서 FP16 경고 방지
        )
        
        full_text_zh = ' '.join([seg['text'] for seg in result_zh['segments']])
        chinese_confidence = calculate_chinese_confidence(full_text_zh)
        print(f"   중국어 신뢰도: {chinese_confidence:.2%}")
        
    except Exception as e:
        print(f"   중국어 전사 실패: {e}")
        result_zh = None
        chinese_confidence = 0.0
    
    # 3. 자동 감지 모드로도 시도
    try:
        print("   자동 감지 모드 시도...")
        result_auto = model.transcribe(
            audio_path,
            task='transcribe',
            verbose=False,
            word_timestamps=True,
            temperature=0.0,
            condition_on_previous_text=False,
            fp16=False  # CPU에서 FP16 경고 방지
        )
        
        full_text_auto = ' '.join([seg['text'] for seg in result_auto['segments']])
        auto_lang = result_auto.get('language', 'unknown')
        auto_confidence = calculate_language_confidence(full_text_auto, auto_lang)
        print(f"   자동 감지: {auto_lang} (신뢰도: {auto_confidence:.2%})")
        
    except Exception as e:
        print(f"   자동 감지 전사 실패: {e}")
        result_auto = None
        auto_confidence = 0.0
        auto_lang = 'unknown'
    
    # 4. 최적 결과 선택
    candidates = []
    
    if result_ko and korean_confidence > 0.3:
        candidates.append((result_ko, 'ko', korean_confidence))
    
    if result_zh and chinese_confidence > 0.3:
        candidates.append((result_zh, 'zh', chinese_confidence))
    
    if result_auto and auto_confidence > 0.3:
        candidates.append((result_auto, auto_lang, auto_confidence))
    
    if candidates:
        # 신뢰도가 가장 높은 결과 선택
        best_result, best_lang, best_confidence = max(candidates, key=lambda x: x[2])
        print(f"   최종 선택: {get_language_name(best_lang)} (신뢰도: {best_confidence:.2%})")
        return best_result, best_lang
    else:
        # 모든 시도가 실패한 경우 자동 감지 결과 사용
        print("   모든 언어 감지 실패, 자동 감지 결과 사용")
        if result_auto:
            return result_auto, auto_lang
        elif result_zh:
            return result_zh, 'zh'
        elif result_ko:
            return result_ko, 'ko'
        else:
            raise Exception("모든 전사 시도 실패")

def calculate_korean_confidence(text):
    """한국어 텍스트의 신뢰도 계산"""
    import re
    
    if not text:
        return 0.0
    
    # 한글 문자 비율
    korean_chars = len(re.findall(r'[가-힣]', text))
    korean_ratio = korean_chars / len(text)
    
    # 한국어 특징적 패턴 (더 엄격하게)
    korean_patterns = [
        r'입니다', r'습니다', r'했습니다', r'있습니다', r'됩니다',
        r'이에요', r'예요', r'해요', r'이죠', r'죠',
        r'저는', r'제가', r'우리가', r'그것은', r'이것은',
        r'그래서', r'그런데', r'하지만', r'그리고'
    ]
    
    pattern_matches = sum(len(re.findall(pattern, text)) for pattern in korean_patterns)
    pattern_score = min(pattern_matches / 5, 0.4)  # 최대 40% 가중치
    
    # 한글이 50% 이상이어야 한국어로 인정
    if korean_ratio < 0.5:
        return korean_ratio * 0.3  # 페널티 적용
    
    return korean_ratio * 0.6 + pattern_score

def calculate_chinese_confidence(text):
    """중국어 텍스트의 신뢰도 계산"""
    import re
    
    if not text:
        return 0.0
    
    # 한자 문자 비율
    chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
    chinese_ratio = chinese_chars / len(text)
    
    # 한글이 포함되어 있으면 중국어 신뢰도 대폭 감소
    korean_chars = len(re.findall(r'[가-힣]', text))
    if korean_chars > 0:
        return chinese_ratio * 0.2  # 한글이 있으면 중국어 신뢰도 80% 감소
    
    # 중국어 특징적 패턴
    chinese_patterns = [
        r'的', r'了', r'在', r'是', r'我', r'你', r'他', r'她',
        r'我们', r'你们', r'他们', r'这个', r'那个', r'什么', r'怎么',
        r'可以', r'应该', r'需要', r'希望', r'认为'
    ]
    
    pattern_matches = sum(len(re.findall(pattern, text)) for pattern in chinese_patterns)
    pattern_score = min(pattern_matches / 5, 0.4)  # 최대 40% 가중치
    
    # 한자가 70% 이상이어야 중국어로 인정
    if chinese_ratio < 0.7:
        return chinese_ratio * 0.4  # 페널티 적용
    
    return chinese_ratio * 0.6 + pattern_score

def calculate_language_confidence(text, language):
    """특정 언어에 대한 신뢰도 계산"""
    if language == 'ko':
        return calculate_korean_confidence(text)
    elif language == 'zh':
        return calculate_chinese_confidence(text)
    else:
        return 0.5  # 기본값

def transcribe_by_speakers(audio_path, model, speaker_segments):
    """화자별로 오디오를 분할하여 각각 언어 감지 및 전사"""
    import tempfile
    import subprocess
    
    all_segments = []
    speaker_languages = {}
    
    # 화자별로 그룹화
    speakers = {}
    for segment in speaker_segments:
        speaker = segment['speaker']
        if speaker not in speakers:
            speakers[speaker] = []
        speakers[speaker].append(segment)
    
    print(f"화자별 언어 감지 및 전사 진행 중... ({len(speakers)}명의 화자)")
    
    for speaker_id, segments in speakers.items():
        print(f"\n🎤 {speaker_id} 처리 중...")
        
        # 해당 화자의 모든 세그먼트를 하나의 임시 오디오 파일로 결합
        temp_audio_path = create_speaker_audio(audio_path, segments)
        
        if temp_audio_path:
            try:
                # 향상된 언어 감지 및 전사
                result, detected_language = transcribe_with_language_detection(
                    model, temp_audio_path
                )
                
                speaker_languages[speaker_id] = detected_language
                
                lang_name = get_language_name(detected_language)
                print(f"   최종 언어: {lang_name} ({detected_language})")
                
                # 원본 타임스탬프에 맞춰 세그먼트 조정
                adjusted_segments = adjust_segments_to_original_time(
                    result['segments'], segments
                )
                all_segments.extend(adjusted_segments)
                
            except Exception as e:
                print(f"   ⚠️ {speaker_id} 처리 중 오류: {e}")
                speaker_languages[speaker_id] = 'unknown'
            finally:
                # 임시 파일 삭제
                if os.path.exists(temp_audio_path):
                    os.remove(temp_audio_path)
    
    # 시간순으로 정렬
    all_segments.sort(key=lambda x: x['start'])
    
    return all_segments, speaker_languages

def create_speaker_audio(original_audio_path, speaker_segments):
    """특정 화자의 세그먼트들을 결합하여 임시 오디오 파일 생성"""
    import tempfile
    
    try:
        # 임시 파일 생성
        temp_fd, temp_path = tempfile.mkstemp(suffix='.wav')
        os.close(temp_fd)
        
        # ffmpeg 필터 생성 (화자의 모든 세그먼트 결합)
        filter_parts = []
        for i, segment in enumerate(speaker_segments):
            start = segment['start']
            duration = segment['end'] - segment['start']
            filter_parts.append(f"[0:a]atrim=start={start}:duration={duration},asetpts=PTS-STARTPTS[a{i}]")
        
        if len(filter_parts) > 1:
            # 여러 세그먼트를 연결
            inputs = ''.join(f"[a{i}]" for i in range(len(filter_parts)))
            concat_filter = f"{inputs}concat=n={len(filter_parts)}:v=0:a=1[out]"
            filter_complex = ';'.join(filter_parts) + ';' + concat_filter
            output_map = '[out]'
        else:
            # 단일 세그먼트
            filter_complex = filter_parts[0]
            output_map = '[a0]'
        
        # ffmpeg 명령어 실행
        command = [
            'ffmpeg',
            '-i', original_audio_path,
            '-filter_complex', filter_complex,
            '-map', output_map,
            '-acodec', 'pcm_s16le',
            '-ar', '16000',
            '-ac', '1',
            temp_path,
            '-y'
        ]
        
        subprocess.run(command, 
                      check=True, 
                      stdout=subprocess.DEVNULL, 
                      stderr=subprocess.DEVNULL)
        
        return temp_path
        
    except Exception as e:
        print(f"   ⚠️ 화자 오디오 생성 실패: {e}")
        return None

def adjust_segments_to_original_time(transcribed_segments, speaker_segments):
    """전사된 세그먼트의 타임스탬프를 원본 오디오 시간에 맞춰 조정"""
    adjusted_segments = []
    
    # 화자 세그먼트들의 총 시간 계산
    total_speaker_duration = sum(seg['end'] - seg['start'] for seg in speaker_segments)
    
    for segment in transcribed_segments:
        # 상대적 시간을 절대적 시간으로 변환
        relative_start = segment['start']
        relative_end = segment['end']
        
        # 해당하는 원본 세그먼트 찾기
        cumulative_time = 0
        for speaker_seg in speaker_segments:
            seg_duration = speaker_seg['end'] - speaker_seg['start']
            
            if cumulative_time <= relative_start < cumulative_time + seg_duration:
                # 이 세그먼트 내에 있음
                offset_in_segment = relative_start - cumulative_time
                actual_start = speaker_seg['start'] + offset_in_segment
                
                # 끝 시간도 계산
                segment_end_offset = relative_end - cumulative_time
                if segment_end_offset <= seg_duration:
                    actual_end = speaker_seg['start'] + segment_end_offset
                else:
                    # 다음 세그먼트로 넘어감
                    actual_end = speaker_seg['end']
                
                adjusted_segment = segment.copy()
                adjusted_segment['start'] = actual_start
                adjusted_segment['end'] = actual_end
                adjusted_segments.append(adjusted_segment)
                break
            
            cumulative_time += seg_duration
    
    return adjusted_segments

def get_language_name(language_code):
    """언어 코드를 한국어 이름으로 변환"""
    language_names = {
        'zh': '중국어',
        'ko': '한국어',
        'en': '영어',
        'ja': '일본어',
        'unknown': '알 수 없음'
    }
    return language_names.get(language_code, f'기타 ({language_code})')

def format_transcript_with_segments_and_languages(segments, segment_languages):
    """세그먼트별 언어 정보를 포함한 transcript 포맷팅"""
    formatted_lines = []
    
    # 세그먼트를 시간대별로 그룹화하여 언어 정보 매칭
    segment_duration = 15  # 기본 세그먼트 길이
    
    for segment in segments:
        start_time = segment['start']
        text = segment['text'].strip()
        
        # 해당 시간대의 세그먼트 찾기
        segment_index = int(start_time / segment_duration)
        segment_name = f"세그먼트_{segment_index + 1}"
        
        language = segment_languages.get(segment_name, 'unknown')
        lang_name = get_language_name(language)
        
        # 시간 정보와 언어 정보 포함
        time_str = f"{int(start_time//60):02d}:{int(start_time%60):02d}"
        formatted_lines.append(f"[{time_str} - {lang_name}]: {text}")
    
    return '\n'.join(formatted_lines)

def format_transcript_with_speakers_and_languages(whisper_segments, speaker_segments, speaker_languages):
    """화자 정보와 언어 정보를 포함한 transcript 포맷팅"""
    formatted_lines = []
    current_speaker = None
    current_text = []
    
    for segment in whisper_segments:
        timestamp = (segment['start'] + segment['end']) / 2
        speaker = find_speaker_at_time(timestamp, speaker_segments)
        text = segment['text'].strip()
        
        if speaker != current_speaker:
            # 이전 화자의 텍스트 저장
            if current_text:
                language = speaker_languages.get(current_speaker, 'unknown')
                lang_name = get_language_name(language)
                formatted_lines.append(f"[{current_speaker} - {lang_name}]: {' '.join(current_text)}\n")
                current_text = []
            
            current_speaker = speaker
        
        current_text.append(text)
    
    # 마지막 화자의 텍스트 저장
    if current_text:
        language = speaker_languages.get(current_speaker, 'unknown')
        lang_name = get_language_name(language)
        formatted_lines.append(f"[{current_speaker} - {lang_name}]: {' '.join(current_text)}\n")
    
    return '\n'.join(formatted_lines)

def write_srt_with_languages(segments, output_path, speaker_segments=None, speaker_languages=None):
    """SRT 자막 파일 생성 (화자 정보 및 언어 정보 포함)"""
    with open(output_path, 'w', encoding='utf-8') as f:
        for i, segment in enumerate(segments, start=1):
            start = format_timestamp(segment['start'])
            end = format_timestamp(segment['end'])
            text = segment['text'].strip()
            
            # 화자 정보 및 언어 정보 추가
            if speaker_segments and speaker_languages:
                timestamp = (segment['start'] + segment['end']) / 2
                speaker = find_speaker_at_time(timestamp, speaker_segments)
                language = speaker_languages.get(speaker, 'unknown')
                lang_name = get_language_name(language)
                text = f"[{speaker} - {lang_name}] {text}"
            elif speaker_segments:
                timestamp = (segment['start'] + segment['end']) / 2
                speaker = find_speaker_at_time(timestamp, speaker_segments)
                text = f"[{speaker}] {text}"
            
            f.write(f"{i}\n")
            f.write(f"{start} --> {end}\n")
            f.write(f"{text}\n\n")

def find_speaker_at_time(timestamp, speaker_segments):
    """특정 시간의 화자 찾기"""
    if not speaker_segments:
        return None
    
    for segment in speaker_segments:
        if segment['start'] <= timestamp <= segment['end']:
            return segment['speaker']
    
    # 가장 가까운 화자 찾기
    closest = min(speaker_segments, 
                 key=lambda s: min(abs(s['start'] - timestamp), abs(s['end'] - timestamp)))
    return closest['speaker']

def format_transcript_with_speakers(whisper_segments, speaker_segments):
    """화자 정보를 포함한 transcript 포맷팅"""
    formatted_lines = []
    current_speaker = None
    current_text = []
    
    for segment in whisper_segments:
        timestamp = (segment['start'] + segment['end']) / 2
        speaker = find_speaker_at_time(timestamp, speaker_segments)
        text = segment['text'].strip()
        
        if speaker != current_speaker:
            # 이전 화자의 텍스트 저장
            if current_text:
                formatted_lines.append(f"[{current_speaker}]: {' '.join(current_text)}\n")
                current_text = []
            
            current_speaker = speaker
        
        current_text.append(text)
    
    # 마지막 화자의 텍스트 저장
    if current_text:
        formatted_lines.append(f"[{current_speaker}]: {' '.join(current_text)}\n")
    
    return '\n'.join(formatted_lines)

def format_transcript_simple(whisper_segments):
    """화자 분리 없이 세그먼트별로 구분"""
    formatted_lines = []
    
    for i, segment in enumerate(whisper_segments, 1):
        text = segment['text'].strip()
        # 긴 침묵이나 문맥 변화로 화자 전환 추정
        if i == 1 or segment['start'] - whisper_segments[i-2]['end'] > 2.0:
            formatted_lines.append(f"\n[발화 {i}]: {text}")
        else:
            formatted_lines.append(f"[발화 {i}]: {text}")
    
    return '\n'.join(formatted_lines)

def write_srt(segments, output_path, speaker_segments=None):
    """SRT 자막 파일 생성 (화자 정보 포함)"""
    with open(output_path, 'w', encoding='utf-8') as f:
        for i, segment in enumerate(segments, start=1):
            start = format_timestamp(segment['start'])
            end = format_timestamp(segment['end'])
            text = segment['text'].strip()
            
            # 화자 정보 추가
            if speaker_segments:
                timestamp = (segment['start'] + segment['end']) / 2
                speaker = find_speaker_at_time(timestamp, speaker_segments)
                text = f"[{speaker}] {text}"
            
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
    print("(중국어/한국어 자동 감지 + 화자 분리)")
    print("=" * 60)
    print()
    
    # 의존성 확인
    check_dependencies()
    
    # 사용자 설정
    page_url = "https://tv.cctv.com/2026/01/02/VIDENPwFWsLm2mLhbAXxdlTo260102.shtml"
    
    # Whisper 모델 크기
    # base: 빠르지만 언어 감지 정확도 낮음
    # small: 균형잡힌 속도와 정확도 (권장)
    # medium: 더 정확한 다국어 감지 (시간이 더 걸림)
    # large: 최고 정확도 (가장 오래 걸림)
    model_size = "small"  # 테스트를 위해 small 모델 사용 (medium은 너무 오래 걸림)
    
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
    print("3단계: 화자 분리 + 음성-텍스트 변환")
    print("=" * 60)
    transcript, text_path, json_path, srt_path = transcribe_audio_with_speakers(
        audio_path, model_size
    )
    
    if transcript:
        print("\n" + "=" * 60)
        print("✅ 모든 작업 완료!")
        print("=" * 60)
        print(f"\n📹 비디오: {video_path}")
        print(f"🎵 오디오: {audio_path}")
        print(f"📝 텍스트: {text_path}")
        print(f"📊 상세정보: {json_path}")
        print(f"📄 자막: {srt_path}")
        
        print("\n" + "-" * 60)
        print("추출된 텍스트 미리보기:")
        print("-" * 60)
        preview_length = 800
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