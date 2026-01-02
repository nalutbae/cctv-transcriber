#!/usr/bin/env python3
"""
결과 분석 스크립트
"""

def analyze_text(text, label):
    """텍스트 분석"""
    import re
    
    print(f"\n=== {label} 분석 ===")
    print(f"전체 텍스트: {text}")
    print(f"텍스트 길이: {len(text)}")
    
    # 한글 문자 분석
    korean_chars = re.findall(r'[가-힣]', text)
    korean_count = len(korean_chars)
    korean_ratio = korean_count / len(text) if text else 0
    print(f"한글 문자 수: {korean_count}")
    print(f"한글 비율: {korean_ratio:.2%}")
    
    # 한자 문자 분석
    chinese_chars = re.findall(r'[\u4e00-\u9fff]', text)
    chinese_count = len(chinese_chars)
    chinese_ratio = chinese_count / len(text) if text else 0
    print(f"한자 문자 수: {chinese_count}")
    print(f"한자 비율: {chinese_ratio:.2%}")
    
    # 한국어 패턴 분석
    korean_patterns = [
        r'입니다', r'습니다', r'했습니다', r'있습니다', r'됩니다',
        r'이에요', r'예요', r'해요', r'이죠', r'죠',
        r'저는', r'제가', r'우리가', r'그것은', r'이것은',
        r'그래서', r'그런데', r'하지만', r'그리고'
    ]
    
    korean_pattern_matches = []
    for pattern in korean_patterns:
        matches = re.findall(pattern, text)
        if matches:
            korean_pattern_matches.extend(matches)
    
    print(f"한국어 패턴 매치: {korean_pattern_matches}")
    
    # 중국어 패턴 분석
    chinese_patterns = [
        r'的', r'了', r'在', r'是', r'我', r'你', r'他', r'她',
        r'我们', r'你们', r'他们', r'这个', r'那个', r'什么', r'怎么',
        r'可以', r'应该', r'需要', r'希望', r'认为'
    ]
    
    chinese_pattern_matches = []
    for pattern in chinese_patterns:
        matches = re.findall(pattern, text)
        if matches:
            chinese_pattern_matches.extend(matches)
    
    print(f"중국어 패턴 매치: {chinese_pattern_matches}")

if __name__ == "__main__":
    # 테스트 결과 분석
    korean_result = " 오늘 정ու  합니다.  그만큼 우리가 중국과의 관계를 중시한다는 점을  생각해 주시면 좋겠습니다.  뭐 봉환기를 옮기고 대통령 진무실을 옮기는 것은  아마 약간의 비정상을 정상"
    
    chinese_result = "今天我們來到了青馬台 即將在這裏對話韓國總統李在民 將中國作為2026年新年首訪的目的地 李在民總統希望如何推動中韓關係向前發展 率領大約200人的青貿團復華"
    
    analyze_text(korean_result, "한국어 모드 결과")
    analyze_text(chinese_result, "중국어 모드 결과")
    
    print("\n=== 결론 ===")
    print("한국어 모드 결과에 실제 한국어가 포함되어 있음을 확인")
    print("중국어 모드 결과는 한국어 발음을 중국어로 잘못 인식한 것으로 보임")