#!/usr/bin/env python3
"""
빠른 언어 감지 테스트 - 처음 2분만 처리
"""

import os
import subprocess
import tempfile
import sys

def extract_test_segment(audio_path, start_time=0, duration=120):
    """테스트용 오디오 세그먼트 추출 (2분)"""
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

def calculate_korean_confidence(text):
    """한국어 텍스트의 신뢰도 계산 (개선된 버전)"""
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
    """중국어 텍스트의 신뢰도 계산 (개선된 버전)"""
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

def transcribe_with_improved_detection(model, audio_path):
    """개선된 언어 감지로 전사 - 한국어 우선 정책"""
    
    print("   개선된 다중 언어 모드로 전사 시도 중...")
    
    # 1. 한국어로 먼저 전사 (한국어 우선 정책)
    try:
        print("   한국어 모드 시도...")
        result_ko = model.transcribe(
            audio_path,
            language='ko',
            task='transcribe',
            verbose=False,
            fp16=False
        )
        
        text_ko = ' '.join([seg['text'] for seg in result_ko['segments']])
        korean_confidence = calculate_korean_confidence(text_ko)
        print(f"   한국어 신뢰도: {korean_confidence:.2%}")
        print(f"   한국어 결과 샘플: {text_ko[:100]}...")
        
        # 한국어 신뢰도가 50% 이상이면 바로 한국어로 결정
        if korean_confidence >= 0.5:
            print(f"   한국어 신뢰도 충분 → 한국어로 확정")
            return result_ko, 'ko'
        
    except Exception as e:
        print(f"   한국어 전사 실패: {e}")
        result_ko = None
        korean_confidence = 0.0
    
    # 2. 한국어 신뢰도가 낮을 때만 중국어 시도
    try:
        print("   중국어 모드 시도...")
        result_zh = model.transcribe(
            audio_path,
            language='zh',
            task='transcribe',
            verbose=False,
            fp16=False
        )
        
        text_zh = ' '.join([seg['text'] for seg in result_zh['segments']])
        chinese_confidence = calculate_chinese_confidence(text_zh)
        print(f"   중국어 신뢰도: {chinese_confidence:.2%}")
        print(f"   중국어 결과 샘플: {text_zh[:100]}...")
        
    except Exception as e:
        print(f"   중국어 전사 실패: {e}")
        result_zh = None
        chinese_confidence = 0.0
    
    # 3. 최종 결정 (한국어 우선)
    if korean_confidence >= 0.3:  # 한국어 임계값 낮춤
        print(f"   최종 선택: 한국어 (신뢰도: {korean_confidence:.2%})")
        return result_ko, 'ko'
    elif chinese_confidence >= 0.7:  # 중국어 임계값 높임
        print(f"   최종 선택: 중국어 (신뢰도: {chinese_confidence:.2%})")
        return result_zh, 'zh'
    else:
        print("   신뢰도가 모두 낮음, 한국어 우선 선택")
        if result_ko:
            return result_ko, 'ko'
        elif result_zh:
            return result_zh, 'zh'
        else:
            # 자동 감지 시도
            result_auto = model.transcribe(audio_path, task='transcribe', verbose=False, fp16=False)
            return result_auto, result_auto.get('language', 'unknown')

def quick_test():
    """빠른 테스트"""
    try:
        import whisper
        import torch
        
        # 기존 오디오 파일 경로
        audio_path = "output/audios/[高端访谈]专访韩国总统李在明.wav"
        
        if not os.path.exists(audio_path):
            print(f"오디오 파일을 찾을 수 없습니다: {audio_path}")
            return
        
        print("=" * 60)
        print("빠른 언어 감지 테스트 (처음 2분)")
        print("=" * 60)
        
        # 2분 테스트 세그먼트 추출
        print("테스트용 오디오 세그먼트 추출 중...")
        test_audio = extract_test_segment(audio_path, start_time=0, duration=120)
        
        if not test_audio:
            return
        
        try:
            # Whisper 모델 로드
            print("Whisper 모델 로딩 중...")
            device = "cuda" if torch.cuda.is_available() else "cpu"
            model = whisper.load_model("base", device=device)  # 빠른 테스트를 위해 base 모델
            
            print(f"디바이스: {device}")
            print()
            
            # 개선된 언어 감지로 전사
            result, detected_lang = transcribe_with_improved_detection(model, test_audio)
            
            if result:
                full_text = ' '.join([seg['text'] for seg in result['segments']])
                print(f"\n최종 결과:")
                print(f"언어: {detected_lang}")
                print(f"텍스트: {full_text}")
            
            print("\n" + "=" * 60)
            print("테스트 완료")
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
    quick_test()