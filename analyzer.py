import math
import re
import argparse
from collections import Counter

def load_wordlist(filename):
    try:
        with open(filename, "r", encoding="utf-8", errors="ignore") as f:
            return set(line.strip().lower() for line in f if line.strip())
    except FileNotFoundError:
        print(f"⚠️ File not found: {filename}")
        return set()

COMMON_PASSWORDS = load_wordlist("10k-most-common.txt")
DICTIONARY = load_wordlist("english_dictionary.txt")

KEYBOARD_PATTERNS = ["qwerty","asdf","zxcvbn","12345","password","qazwsx"]

def charset_size(password: str) -> int:
    sizes = 0
    if re.search(r"[a-z]", password): sizes += 26
    if re.search(r"[A-Z]", password): sizes += 26
    if re.search(r"[0-9]", password): sizes += 10
    if re.search(r"[^a-zA-Z0-9]", password): sizes += 32
    return sizes

def shannon_entropy(password: str) -> float:
    if not password:
        return 0.0
    counts = Counter(password)
    length = len(password)
    ent = 0.0
    for count in counts.values():
        p = count / length
        ent -= p * math.log2(p)
    return ent * length

def estimate_entropy_by_charset(password: str) -> float:
    size = charset_size(password)
    if size <= 0:
        return 0.0
    return math.log2(size) * len(password)

def has_repeated_sequence(password: str) -> bool:
    if re.search(r'(.)\1\1', password):
        return True
    for L in range(1, 4):
        if len(password) >= L*2:
            if password[:L] * (len(password)//L) == password[:L*(len(password)//L)]:
                return True
    return False

def has_sequential_chars(password: str, seq_len=4) -> bool:
    s = password.lower()
    for i in range(len(s)-seq_len+1):
        chunk = s[i:i+seq_len]
        codes = [ord(c) for c in chunk]
        if all(codes[j]+1 == codes[j+1] for j in range(len(codes)-1)):
            return True
        if all(codes[j]-1 == codes[j+1] for j in range(len(codes)-1)):
            return True
    return False

def leetspeak_to_plain(pw: str) -> str:
    subs = (('4','a'),('3','e'),('0','o'),('1','l'),('5','s'),('7','t'),('$','s'),('@','a'))
    s = pw.lower()
    for a,b in subs:
        s = s.replace(a,b)
    return s

def contains_dictionary_word(password: str) -> bool:
    s = leetspeak_to_plain(password)
    for i in range(len(s)):
        for j in range(i+4, len(s)+1):
            if s[i:j] in DICTIONARY:
                return True
    return False

def analyze(password: str) -> dict:
    score = 0
    reasons = []
    length = len(password)

    if length >= 16:
        score += 40
        reasons.append("Very long (>=16) → +40")
    elif length >= 12:
        score += 28
        reasons.append("Long (12-15) → +28")
    elif length >= 8:
        score += 15
        reasons.append("Moderate length (8-11) → +15")
    else:
        reasons.append("Short (<8) → +0 (penalty)")

    lower = bool(re.search(r"[a-z]", password))
    upper = bool(re.search(r"[A-Z]", password))
    digit = bool(re.search(r"[0-9]", password))
    symbol = bool(re.search(r"[^a-zA-Z0-9]", password))
    classes = sum((lower, upper, digit, symbol))
    score += classes * 7
    reasons.append(f"Character classes: {classes} classes → +{classes*7}")
    if classes == 4:
        score += 2
        reasons.append("All 4 classes used → +2")

    ent = min(20, estimate_entropy_by_charset(password) / 4)
    score += ent
    reasons.append(f"Estimated entropy contribution → +{ent:.1f}")

    penalties = 0
    if password.lower() in COMMON_PASSWORDS:
        penalties += 70
        reasons.append("Password is a known common password → -70")
    if contains_dictionary_word(password):
        penalties += 30
        reasons.append("Contains dictionary word (or leetspeak) → -30")
    if has_repeated_sequence(password):
        penalties += 15
        reasons.append("Repeated characters or sequence → -15")
    if has_sequential_chars(password):
        penalties += 15
        reasons.append("Sequential characters detected → -15")
    for pat in KEYBOARD_PATTERNS:
        if pat in password.lower():
            penalties += 25
            reasons.append(f"Keyboard pattern '{pat}' found → -25")
            break

    score -= penalties
    reasons.append(f"Total penalties → -{penalties}")

    score = max(0, min(100, int(round(score))))
    if score < 30:
        category = "Very weak"
    elif score < 50:
        category = "Weak"
    elif score < 70:
        category = "Fair"
    elif score < 85:
        category = "Strong"
    else:
        category = "Very strong"

    suggestions = []
    if length < 12:
        suggestions.append("Use a longer password (12+ chars).")
    if classes < 3:
        suggestions.append("Include a mix of upper, lower, digits, and symbols.")
    if contains_dictionary_word(password):
        suggestions.append("Avoid dictionary words or common phrases.")
    if password.lower() in COMMON_PASSWORDS:
        suggestions.append("Do not use common passwords.")
    if has_repeated_sequence(password) or has_sequential_chars(password):
        suggestions.append("Avoid repeated or simple sequences.")

    return {
        "password": password,
        "length": length,
        "score": score,
        "category": category,
        "entropy_estimate": estimate_entropy_by_charset(password),
        "shannon_entropy": shannon_entropy(password),
        "reasons": reasons,
        "suggestions": suggestions
    }

def main():
    parser = argparse.ArgumentParser(description="Password Analyzer")
    parser.add_argument("-p","--password", help="Password to analyze (use quotes). If omitted, you'll be prompted.")
    args = parser.parse_args()
    if args.password:
        pw = args.password
    else:
        pw = input("Enter password to analyze: ").strip()
    result = analyze(pw)
    print("="*40)
    print(f"Password: {result['password']}")
    print(f"Length: {result['length']}")
    print(f"Score: {result['score']} ({result['category']})")
    print(f"Entropy (charset estimate): {result['entropy_estimate']:.1f} bits")
    print(f"Shannon entropy: {result['shannon_entropy']:.1f} bits")
    print("-"*40)
    print("Reasons:")
    for r in result['reasons']:
        print(" -", r)
    print("-"*40)
    print("Suggestions:")
    for s in result['suggestions']:
        print(" -", s)
    print("="*40)

if __name__ == "__main__":
    main()
