"""Mathematics in English text, written so that dizione reads it as it is said: "7x" is "seven x", not "seven times";
"x^2 - 3x" is "x squared minus three x". Everything here asks for a sign or a figure beside single letters, figures
or brackets, so that ordinary text ("10x faster", "A/B", "Monday - Friday", "2024-11-15", "f*ck") stays as it was."""
from __future__ import annotations

import math
import re

from . import greek

#: Settings > Reading text > Improved math reading
on = True

#: words after "10x" that make it "ten times": "10x faster", "2x speed", "5x the price", "3x a day"
_MULTIPLIED = (r"(?:more|less|fewer|the|per|every|each|as\s+(?:many|much|often|fast|big|large|long|high|strong|[a-z]+\s+as)|as(?=\s*$)|(?:a|an)\s+(?:second|minute|hour|day|night|week|month|year)|daily|weekly|monthly|speed|speeds|zoom|optical|digital|magnification|"
               r"playback|return|returns|growth|improvement|increase|gain|gains|revenue|engineer|engineers|leverage|multiplier|"
               r"boost|xp|points|rewards|damage|slow(?:er)?|fast|worse|better|(?!(?:over|under|after|other|either|never|whether|"
               r"together|however|number|answer|integer|letter|user|paper|chapter|parameter|matter|power|order|per)\b)[a-z]{2,}er)\b")
_TIMES = re.compile(r"(?<![\w.,^])(?!0[xX])(\d+(?:\.\d+)?)[xX](?=\s+" + _MULTIPLIED + ")", re.I | re.M)
#: "sped up 2x", "it's 10x", "up 3x": the figure is how many times
_TIMES_AFTER = re.compile(r"(?<=\b)((?:up|down|grew|grow|by|at|zoom|speed|playback|increased|over|about|almost|nearly|around)\s+(?:to\s+|by\s+)?)"
                          r"(\d+(?:\.\d+)?)[xX](?=\s*(?:[.,;:!?)]|$))", re.I)
#: "divide by 7x", "an equation about 3x": there it is the unknown after all
_ABOUT_MATH = re.compile(r"\b(?:divi[ds]|multipl|factor|subtract|add|equation|formula|expression|term|solve|simplif|differentia|integra|"
                         r"coefficient|variable|algebra|squared|equals|replace)", re.I)
_SIZE = re.compile(r"(?<![\w.,/^])(?!0)\d+(?:\.\d+)?(?:[xX×]\d+(?:\.\d+)?)+(?![\w^]|\.\d)")  # 3x4, 1920x1080, 3x3x3
_A_DAY = re.compile(r"(?<=\d)\s?[xX](?=\s(?:a|per)\s(?:day|week|month|year)\b)")
_BIG_SIZE = re.compile(r"(?<![\w.,/])(\d{3,5})\s[xX×]\s(\d{3,5})(?![\w.,]\d)")
_UNKNOWN = re.compile(r"(?<![\w.])(?!0[xX])(\d+(?:\.\d+)?)[xX](?![\w'’])")

_RAISED = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻ⁿˣ", "0123456789+-nx")
_SMALL = re.compile(r"(?<=[\w)])(?<![A-Za-z][A-Za-z])([⁺⁻]?[⁰¹²³⁴⁵⁶⁷⁸⁹ⁿˣ]+)")
_POWER = re.compile(r"(?:(?<=[\d)π])|(?<=(?<![A-Za-z0-9_'’^])[A-Za-z])|(?<=\d[A-Za-z]))\^(?:\((?P<inside>[^()]{1,20})\)|(?P<plain>[-+−]?(?:\d+(?:\.\d+)?|[A-Za-z](?![A-Za-z]))))")
#: "E = mc^2", "5 cm^2": after several letters, as the raised figure, which dizione reads right after units too
_POWER_OF_WORD = re.compile(r"(?<=(?<![A-Za-z^])[A-Za-z]{2})\^([23])(?![\w.]\d|\w)")

# a value: a figure with or without letters (3, 2.5, 4ac), one letter, or what a bracket or a power closes or opens
_LEFT = r"(?:(?<=[)π²³|])|(?<=factorial )|(?<=(?<![\w'’$.-])[a-zA-Z])|(?<=\d[a-zA-Z])|(?<=\d))"
_TERM = r"(?:\d+(?:\.\d+)?[a-zA-Z]{0,3}|[a-zA-Z]|√|π)(?![\w'’])"
_RIGHT = r"(?=-?(?:" + _TERM + r"|\())"
_TIMES_SIGN = re.compile(_LEFT + r"(\s?)[*·⋅∙](?!\*)\1" + _RIGHT)
_MINUS = re.compile(_LEFT + r"(\s?)[-–−]\1" + _RIGHT)
_PLUS = re.compile(r"(?<=[\w)²³])(\s?)\+\1" + _RIGHT)
_OVER = re.compile(_LEFT + r"(\s?)/\1" + _RIGHT)
_NEGATIVE = re.compile(r"(?:^|(?<=[=(<>≤≥≠±+*/^,])|(?<=[=<>≤≥≠±+*/^,]\s))[-−](?=(?:[a-zA-Z](?![a-zA-Z])|[√π(\d]))")
_VALUE = re.compile(r"\d*π[a-z]?|\d+(?:\.\d+)?[a-zA-Z]{0,3}|[a-zA-Z]|")
# What makes a line a formula: an unknown with a figure ("3x", "x + 1", "n^2"), or two values with "=" between them.
_UNKNOWN_TERM = re.compile(r"^[-−][xyz]\s?[-−+*/^=]|(?<![\w.'’/@-])(?:(?!0x)\d+(?:\.\d+)?[xyz](?![\w'’])|[xyzn]\s?[-−+*/^=<>≤≥]\s?\d|\d+\s?[-−+*/^=<>≤≥]\s?[xyzn](?![\w'’-])|"
                           r"[xyz]\s?[-−+*/]\s?[xyz](?![\w'’-])|\d+[nxyz]\s?[-−+]\s?\d)|"
                           r"\([^()]*[-−+*/^][^()]*\)!?\s?/\s?[\w(]|[\w)!]\s?/\s?\([^()]*[-−+*/^][^()]*\)|π\s?[-−+*/]\s?[\w(]|[\w)]\s?[-−+*/]\s?π|"
                           r"(?<![\w'’])[\da-zA-Z](?:[²³]|\^\d)")
_RELATION = re.compile(r"(?:(?<=[)²³π|])|(?<=factorial )|(?<=(?<![\w'’$.-])[a-zA-Z])|(?<=(?<![\w.])\d)|(?<=\d[\da-z]))\s?[=≤≥≠≈<>]\s?[-−±]?"
                       r"(?:[√∛∫∑(]|" + _TERM + r"|[a-z]{2,3}\s?[-+*/=]|(?:sin|cos|tan|log|ln)\b)")
_DERIVATIVE = re.compile(r"(?<!\w)d(?P<n>[²2]?)\s?(?P<top>[a-z]?)/d(?P<by>[a-z])(?P=n)(?!\w)")

_FUNCTION_NAMES = {"sin": "sine", "cos": "cosine", "tan": "tangent", "cot": "cotangent", "sec": "secant", "csc": "cosecant",
                   "arcsin": "arc sine", "arccos": "arc cosine", "arctan": "arc tangent", "ln": "natural log of",
                   "sqrt": "square root of", "lim": "limit"}
_FUNCTION = re.compile(r"(?<![\w'’.-])(arcsin|arccos|arctan|sin|cos|tan|cot|sec|csc|ln|sqrt|lim)"
                       r"(?=\s?\(|[²³^]|\s(?:\d*[xyzntabθαβφπ](?![\w'’])|\d+\s?°))")
_CALL = re.compile(r"(?<![\w'’.])([fgh])(['′’]{0,2})\((?=(?:[-−]?\d+|\d*[a-z])\s?(?:\)|[-+−*/^²³,]))")
_LOG = re.compile(r"(?<![\w'’])log_(\d+|[a-z])(?![\w])\s?")
_PRIMED = re.compile(r"(?<![\w'’.])([fghy])(['′’]{1,2}|″)(?=\s?[=+]|\s[-−]\s)")
_PRODUCT = re.compile(r"(?<![\w'’])(?:xy|yx|yz|zy|xyz)(?![\w'’])")  # with "y" for a vowel they would be guessed as words
_FACTORIAL = re.compile(r"(?:(?<=(?<![\w'’.,])[nkmrx])!(?![=\w!?])|(?<=[\d)])!(?=\s?(?:[=+*/×÷)]|[-−]\s?\d))(?!=\w)|(?<=![-+*/×÷]\d)!(?!\w)|(?<=\w\))!(?!\w)(?<=[-−+*/]\w\)!))")
_ABSOLUTE = re.compile(r"\|([-−]?[^|\s](?:[^|]{0,14}[^|\s])?)\|")
_INDEX = re.compile(r"(?<![\w@/.])a_(?=(?:\d+|[a-z])(?!\w))")

_SIGNS = {"∫": "integral of", "∑": "sum of", "∏": "product of", "∂": "partial", "∇": "nabla", "∈": "in", "∉": "not in",
          "⊂": "subset of", "⊆": "subset of or equal to", "∪": "union", "∩": "intersection", "∅": "empty set", "∀": "for all",
          "∃": "there exists", "∴": "therefore", "∵": "because", "⇒": "implies", "⇔": "if and only if", "∝": "proportional to",
          "⊥": "perpendicular to", "∥": "parallel to", "∠": "angle", "△": "triangle", "∛": "cube root of", "∜": "fourth root of",
          "≡": "equivalent to", "≅": "congruent to", "≪": "much less than", "≫": "much greater than", "∓": "minus or plus",
          "¬": "not", "∧": "and", "∨": "or"}
_SIGN = re.compile("[" + "".join(_SIGNS) + "]")
# The words put in for signs; the mark in front tells them from the text's own ("over a year").
_PUT = "\ue0f3"
MINUS, OVER, TIMES = f" {_PUT}minus ", f" {_PUT}over ", f" {_PUT}times "
_DATE = re.compile(r"\d{1,4}([-/–])\d{1,2}\1\d{1,4}")


def _power(match) -> str:
    power = (match.group("inside") or match.group("plain")).strip().replace("−", "-")
    if power == "2":
        return f" {_PUT}squared "
    if power == "3":
        return f" {_PUT}cubed "
    return f" {_PUT}to the power of " + re.sub(r"^-\s?", "minus ", re.sub(r"(?<=\d)(?=[a-z]$)", " ", power)) + " "


def _derivative(match) -> str:
    second = " squared" if match.group("n") else ""
    top, by = match.group("top").upper(), match.group("by").upper()
    return f" D{second} {top} over D {by}{second} "


def _operators(line: str) -> str:
    """The signs that only mathematics gives these words: "-", "*" and "/" are other things in other text."""
    formula = _UNKNOWN_TERM.search(line) or _RELATION.search(line)

    def sides(match):
        """What stands left and right of the sign, "" for a bracket; None if one of them is no value ("x86-64")."""
        before, after = line[:match.start()], line[match.end():]
        left, right = re.search(r"[\w.'’]*$", before).group(0), re.match(r"-?([\w.'’]*)", after).group(1).rstrip(".")
        if not (_VALUE.fullmatch(left) and _VALUE.fullmatch(right)) or re.search(r"[@/_-]$", before[:len(before) - len(left)]) and not formula:
            return None
        return left, right, before, after

    def figure(value):
        return value.replace(".", "").isdigit()

    def minus(match):
        found = sides(match)
        if not found:
            return match.group(0)
        left, right, before, after = found
        spaced = bool(match.group(1))
        if figure(left) and figure(right) and not spaced:  # "10-15" is a range, unless it is an equation's: "x = 10-3", "10-3+2 = 9"
            sum_ = re.search(r"[=^+*]\s?[\d.\s()+*/-]*$", before) and formula or re.match(r"[\d.\s()+*/×÷-]*=", after)
            return MINUS if sum_ else match.group(0)
        if formula or spaced and all(re.fullmatch(r"[a-z]", side) for side in (left, right)):
            return MINUS
        return match.group(0)

    def over(match):
        found = sides(match)
        if not found:
            return match.group(0)
        left, right, _, after = found
        if figure(left) and figure(right):  # "1/2" is a half, "10 / 2 = 5" a division, "1 / 5" a page
            return f" {_PUT}divided by " if match.group(1) and formula else match.group(0)
        if {left.lower(), right.lower()} <= {"y", "n"} or re.match(r"-?\w+-[a-z]", after):  # yes or no; "x/y-resolution"
            return match.group(0)
        return OVER if formula else match.group(0)

    line = _DATE.sub(lambda m: m.group(0).replace(m.group(1), "\ue0f0" if m.group(1) == "/" else "\ue0f1"), line)
    if formula:
        line = _ABSOLUTE.sub(r" absolute value of \1 ", line)
        line = _NEGATIVE.sub(MINUS, line)
    line = _MINUS.sub(minus, line)
    line = _OVER.sub(over, line)
    line = _TIMES_SIGN.sub(TIMES, line)
    if formula:  # "x--4"; and "equals", which the symbols setting would name "equal"
        line = re.sub(r"(?<=" + _PUT + r"minus )[-−](?=[\w√(])", MINUS.lstrip(), line)
        line = _RELATION.sub(lambda m: m.group(0).replace("=", f" {_PUT}equals ", 1) if "=" in m.group(0) else m.group(0), line)
        line = re.sub(r"\s?(?<![<>!=])=(?=\s?" + _PUT + "minus )", f" {_PUT}equals", line)
        line = _PLUS.sub(f" {_PUT}plus ", line)
    return line.replace("\ue0f0", "/").replace("\ue0f1", "-")


_EQUATION = r"[^\s=<>≤≥≠≈,;.?!:]+(?:\.\d+)?[=<>≤≥≠≈][^\s=,;?!:\"']*[\w)²³]"
#: "y-x=-4 x-y=4", "x = 3 y = 4": the space between two equations that stand in one line
_BETWEEN = re.compile(r"(?<!\S)(" + _EQUATION + r")[ \t]+(?=" + _EQUATION + r"(?!\S))|"
                      r"(?<=[=+*/−-] )(-?\d*[a-z]?|-?\d+\.\d+)[ \t]+(?=-?\d*[a-z](?: [-+] \d*[a-z]?)? = )")


def _each_equation(line: str) -> str:
    """Equations that stand in one line, each on a line of its own: they are heard apart, and the first one sooner."""
    if len(_RELATION.findall(line)) < 2:
        return line
    return _BETWEEN.sub(lambda m: (m.group(1) or m.group(2) or "") + "\n" if m.group(1) or m.group(2) else m.group(0), line)


def said(text: str) -> str:
    """`text` with its mathematics in words, or as dizione reads them right."""
    if not re.search(r"[^A-Za-z\s.,'’\"?:;]", text) or "://" in text:
        return text
    text, named = greek.hide(text, "en")
    text = "".join(_each_equation(line) for line in text.splitlines(keepends=True))
    text = _TIMES.sub(r"\1 times ", text)
    if not _ABOUT_MATH.search(text):
        text = _TIMES_AFTER.sub(r"\1\2 times", text)
    size = " times " if re.search(r"\d\s?=|=\s?\d", text) else " by "
    text = _SIZE.sub(lambda m: re.sub("[xX×]", size, m.group(0)), text)
    text = _A_DAY.sub(" times", text)
    text = _BIG_SIZE.sub(r"\1 by \2", text)
    text = re.sub(r"(?<![\w'’])log[₂₃]|log₁₀", lambda m: "log_" + {"₂": "2", "₃": "3"}.get(m.group(0)[3], "10"), text)
    text = _SMALL.sub(lambda m: f"^({m.group(1).translate(_RAISED)})", text)
    text = _INDEX.sub("\ue0f2 ", text)
    text = _LOG.sub(r"log base \1 of ", text)
    text = _PRIMED.sub(lambda m: m.group(1).upper() + (" double" if len(m.group(2)) > 1 else "") + " prime ", text)
    text = _PRODUCT.sub(lambda m: " ".join(m.group(0).upper()), text)
    text = _DERIVATIVE.sub(_derivative, text)
    text = re.sub(r"(?<![\w.])(\d)!=(\d+)(?![\w.])",  # "3!=6" is true; "3!=7" can only be "not equal"
                  lambda m: f"{m.group(1)} factorial = {m.group(2)}" if math.factorial(int(m.group(1))) == int(m.group(2)) else m.group(0), text)
    text = _FACTORIAL.sub(f" {_PUT}factorial ", text)
    text = "".join(_operators(line) for line in text.splitlines(keepends=True))
    text = _FUNCTION.sub(lambda m: _FUNCTION_NAMES[m.group(1)] + " ", text)
    text = _POWER_OF_WORD.sub(lambda m: "²" if m.group(1) == "2" else "³", text)
    text = _POWER.sub(_power, text)
    text = _CALL.sub(lambda m: m.group(1).upper() + " prime" * len(m.group(2)) + " of (", text)
    text = _SIGN.sub(lambda m: f" {_SIGNS[m.group(0)]} ", text)
    # a letter beside a word put in above is still a letter: "a squared", not the article
    text = re.sub(r"(?<![\w'’])a(?=\s+" + _PUT + r")|(?<=" + _PUT + r"minus )a(?![\w'’])|(?<=" + _PUT + r"over )a(?![\w'’])|(?<=" + _PUT + r"plus )a(?![\w'’])|(?<=" + _PUT + r"equals )a(?![\w'’])|"
                  r"(?<=" + _PUT + r"times )a(?![\w'’])", "\ue0f2", text).replace(_PUT, "")
    text = _UNKNOWN.sub(r"\1 x", text)
    return named(text) if named else text


def install(normalizer, letter) -> None:
    """Have dizione's `normalizer` read mathematics; `letter` writes a letter so that it is named."""
    if "rewrite" in vars(normalizer):  # done already: the Tiny Vanya voices share one
        return
    rewrite = normalizer.rewrite
    normalizer.rewrite = lambda text: rewrite((said(text) if on else text).replace("\ue0f2", letter("a")))
