#!/usr/bin/env python3
"""
언어 감지 테스트 스크립트
"""

def detect_language_from_text(text):
    """텍스트 기반 언어 감지 (한국어/중국어 구분)"""
    import re
    
    # 한국어 특징: 한글 문자
    korean_chars = re.findall(r'[가-힣]', text)
    korean_ratio = len(korean_chars) / len(text) if text else 0
    
    # 중국어 특징: 한자 문자 (한국어 한자 제외)
    chinese_chars = re.findall(r'[\u4e00-\u9fff]', text)
    chinese_ratio = len(chinese_chars) / len(text) if text else 0
    
    print(f"텍스트: {text[:50]}...")
    print(f"한글 비율: {korean_ratio:.2%}")
    print(f"한자 비율: {chinese_ratio:.2%}")
    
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

if __name__ == "__main__":
    # 테스트 텍스트들
    test_texts = [
        "안녕하세요. 저는 한국 사람입니다.",
        "你好，我是中国人。",
        "안녕하세요. 今天天气很好。",  # 혼합
        "Hello, how are you?",  # 영어
        "こんにちは、元気ですか？",  # 일본어
    ]
    
    print("=" * 60)
    print("언어 감지 테스트")
    print("=" * 60)
    
    for i, text in enumerate(test_texts, 1):
        print(f"\n테스트 {i}:")
        detected = detect_language_from_text(text)
        lang_name = get_language_name(detected)
        print(f"감지된 언어: {lang_name} ({detected})")
        print("-" * 40)