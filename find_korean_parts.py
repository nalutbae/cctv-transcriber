#!/usr/bin/env python3
"""
오디오에서 한국어 부분 찾기
"""

import os
import subprocess
import tempfile

def extract_multiple_segments(audio_path, segments):
    """여러 세그먼트 추출하여 테스트"""
    try:
        import whisper
        import torch
        
        device = "cuda" if torch.cuda.is_available() else "cpu"
        model = whisper.load_model("base", device=device)
        
        print("=" * 60)
        print("오디오 세그먼트별 언어 감지")
        print("=" * 60)
        
        for i, (start, duration) in enumerate(segments, 1):
            print(f"\n세그먼트 {i}: {start}초부터 {duration}초간")
            
            # 세그먼트 추출
            temp_fd, temp_path = tempfile.mkstemp(suffix='.wav')
            os.close(temp_fd)
            
            try:
                command = [
                    'ffmpeg',
                    '-i', audio_path,
                    '-ss', str(start),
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
                
                # 자동 감지로 전사
                result = model.transcribe(temp_path, task='transcribe', verbose=False, fp16=False)
                text = ' '.join([seg['text'] for seg in result['segments']])
                detected_lang = result.get('language', 'unknown')
                
                print(f"감지된 언어: {detected_lang}")
                print(f"텍스트: {text}")
                
                # 한글 비율 확인
                import re
                korean_chars = len(re.findall(r'[가-힣]', text))
                korean_ratio = korean_chars / len(text) if text else 0
                print(f"한글 비율: {korean_ratio:.2%}")
                
            finally:
                if os.path.exists(temp_path):
                    os.remove(temp_path)
                    
    except Exception as e:
        print(f"오류 발생: {e}")

if __name__ == "__main__":
    audio_path = "output/audios/[高端访谈]专访韩国总统李在明.wav"
    
    if not os.path.exists(audio_path):
        print(f"오디오 파일을 찾을 수 없습니다: {audio_path}")
        exit(1)
    
    # 다양한 시간대의 세그먼트 테스트
    segments = [
        (0, 30),      # 처음 30초
        (60, 30),     # 1분부터 30초
        (120, 30),    # 2분부터 30초
        (300, 30),    # 5분부터 30초
        (600, 30),    # 10분부터 30초
        (900, 30),    # 15분부터 30초
    ]
    
    extract_multiple_segments(audio_path, segments)