#!/usr/bin/env python3
"""
전사 테스트 스크립트 - 기존 오디오 파일의 일부만 테스트
"""

import os
import subprocess
import tempfile
import sys

def extract_test_segment(audio_path, start_time=0, duration=30):
    """테스트용 오디오 세그먼트 추출"""
    try:
        temp_fd, temp_path = tempfile.mkstemp(suffix='.wav')
        os.close(temp_fd)
        
        command = [
            'ffmpeg',
            '-i', audio_path,
            '-ss', str(start_time),
            '-t', str(duration),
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
        print(f"오디오 세그먼트 추출 실패: {e}")
        return None

def test_transcription():
    """전사 테스트"""
    try:
        import whisper
        import torch
        
        # 기존 오디오 파일 경로
        audio_path = "output/audios/[高端访谈]专访韩国总统李在明.wav"
        
        if not os.path.exists(audio_path):
            print(f"오디오 파일을 찾을 수 없습니다: {audio_path}")
            return
        
        print("=" * 60)
        print("전사 테스트 시작")
        print("=" * 60)
        
        # 30초 테스트 세그먼트 추출
        print("테스트용 오디오 세그먼트 추출 중...")
        test_audio = extract_test_segment(audio_path, start_time=60, duration=30)
        
        if not test_audio:
            return
        
        try:
            # Whisper 모델 로드
            print("Whisper 모델 로딩 중...")
            device = "cuda" if torch.cuda.is_available() else "cpu"
            model = whisper.load_model("base", device=device)
            
            print(f"디바이스: {device}")
            print()
            
            # 1. 한국어로 전사
            print("1. 한국어 모드 전사:")
            result_ko = model.transcribe(
                test_audio,
                language='ko',
                task='transcribe',
                verbose=False,
                fp16=False
            )
            
            text_ko = ' '.join([seg['text'] for seg in result_ko['segments']])
            print(f"결과: {text_ko}")
            print()
            
            # 2. 중국어로 전사
            print("2. 중국어 모드 전사:")
            result_zh = model.transcribe(
                test_audio,
                language='zh',
                task='transcribe',
                verbose=False,
                fp16=False
            )
            
            text_zh = ' '.join([seg['text'] for seg in result_zh['segments']])
            print(f"결과: {text_zh}")
            print()
            
            # 3. 자동 감지
            print("3. 자동 감지 모드 전사:")
            result_auto = model.transcribe(
                test_audio,
                task='transcribe',
                verbose=False,
                fp16=False
            )
            
            text_auto = ' '.join([seg['text'] for seg in result_auto['segments']])
            detected_lang = result_auto.get('language', 'unknown')
            print(f"감지된 언어: {detected_lang}")
            print(f"결과: {text_auto}")
            print()
            
            # 4. 언어 신뢰도 분석
            print("4. 언어 신뢰도 분석:")
            
            # 한국어 신뢰도
            korean_chars = len([c for c in text_ko if '\uac00' <= c <= '\ud7af'])
            korean_ratio = korean_chars / len(text_ko) if text_ko else 0
            print(f"한국어 결과 한글 비율: {korean_ratio:.2%}")
            
            # 중국어 신뢰도
            chinese_chars = len([c for c in text_zh if '\u4e00' <= c <= '\u9fff'])
            chinese_ratio = chinese_chars / len(text_zh) if text_zh else 0
            print(f"중국어 결과 한자 비율: {chinese_ratio:.2%}")
            
            print("\n" + "=" * 60)
            print("분석 완료")
            print("=" * 60)
            
        finally:
            # 임시 파일 삭제
            if os.path.exists(test_audio):
                os.remove(test_audio)
                
    except ImportError:
        print("whisper 패키지가 설치되지 않았습니다.")
    except Exception as e:
        print(f"테스트 중 오류 발생: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_transcription()