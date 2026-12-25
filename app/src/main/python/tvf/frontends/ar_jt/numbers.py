"""Tiny Voca Fast for Android: numbers as Jata-Talk-Mini says them, in the Arabic of Saudi Arabia. Taken from the speak.py of that model
(CC-BY-NC-4.0, Jata); changed: numbers up to 999,999,999,999 are amounts."""
import re

ONES = "صفر|واحد|اثنين|ثلاثة|أربعة|خمسة|ستة|سبعة|ثمانية|تسعة".split("|")
TEENS = "عشرة|إحدعش|اثنعش|ثلاثطعش|أربعطعش|خمسطعش|ستطعش|سبعطعش|ثمنطعش|تسعطعش".split("|")
TENS = "عشرين|ثلاثين|أربعين|خمسين|ستين|سبعين|ثمانين|تسعين".split("|")
HUNDREDS = "مية|ميتين|ثلاثمية|أربعمية|خمسمية|ستمية|سبعمية|ثمانمية|تسعمية".split("|")
THOUSANDS = "ألف|ألفين|ثلاثة آلاف|أربعة آلاف|خمسة آلاف|ستة آلاف|سبعة آلاف|ثمانية آلاف|تسعة آلاف|عشرة آلاف".split("|")
HOURS = "وحدة|ثنتين|ثلاث|أربع|خمس|ست|سبع|ثمان|تسع|عشر|إحدعش|اثنعش".split("|")
NUMBER = re.compile(r"\d+(?:[.,٫]\d+)?")
CLOCK = re.compile(r"\b(\d{1,2}):(\d{2})\b")


def number_words(n):
    """Whole number -> Saudi spoken words (خمسمية وخمسة وعشرين)."""
    if n < 10:
        return ONES[n]
    if n < 20:
        return TEENS[n - 10]
    if n < 100:
        return TENS[n // 10 - 2] if n % 10 == 0 else f"{ONES[n % 10]} و{TENS[n // 10 - 2]}"
    if n < 1000:
        head = HUNDREDS[n // 100 - 1]
        return head if n % 100 == 0 else f"{head} و{number_words(n % 100)}"
    if n < 1_000_000:
        thousands = n // 1000
        head = THOUSANDS[thousands - 1] if thousands <= 10 else f"{number_words(thousands)} ألف"
        return head if n % 1000 == 0 else f"{head} و{number_words(n % 1000)}"
    if n >= 1_000_000_000:  # Tiny Voca Fast
        billions, rest = divmod(n, 1_000_000_000)
        head = "مليار" if billions == 1 else "مليارين" if billions == 2 else f"{number_words(billions)} مليار"
        return head if not rest else f"{head} و{number_words(rest)}"
    millions = n // 1_000_000
    head = "مليون" if millions == 1 else "مليونين" if millions == 2 else f"{number_words(millions)} مليون"
    return head if n % 1_000_000 == 0 else f"{head} و{number_words(n % 1_000_000)}"


def spell_numbers(text):
    """Digits -> words. Long digit runs (phone numbers, codes) are read one digit at a time."""
    text = text.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789"))

    def clock(match):
        hour, minute = int(match.group(1)), int(match.group(2))
        if hour > 23 or minute > 59:
            return match.group()
        if minute == 45:
            hour, tail = hour + 1, " إلا ربع"
        else:
            tail = {0: "", 15: " وربع", 30: " ونص", 20: " وثلث"}.get(minute, f" و{number_words(minute)} دقيقة")
        return f" {HOURS[(hour - 1) % 12]}{tail} "

    def say(match):
        whole, fraction = (re.split(r"[.,٫]", match.group()) + [""])[:2]
        if len(whole) > 12 or (len(whole) > 1 and whole.startswith("0")):
            spoken = " ".join(ONES[int(d)] for d in whole)
        else:
            spoken = number_words(int(whole))
        if fraction:
            spoken += " فاصلة " + (number_words(int(fraction)) if not fraction.startswith("0") else " ".join(ONES[int(d)] for d in fraction))
        return f" {spoken} "

    return NUMBER.sub(say, CLOCK.sub(clock, text))
