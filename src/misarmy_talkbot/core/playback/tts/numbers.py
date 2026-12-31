"""Spell out numbers so TTS reads them as words.

Spanish uses the long scale (groups of 6 digits, millón = 10^6) and English the
short scale (groups of 3 digits, million = 10^6). Each non-zero group is spelled
and suffixed with its scale name. Scale names come from the standard dictionary
tables (see es.wikipedia "Nombres de los números grandes"); a number whose group
has no standard name is read digit by digit.
"""

from collections.abc import Callable
from functools import cache

import regex
from num2words import CONVERTER_CLASSES, num2words

_ES_UNITS = (
    'cero',
    'uno',
    'dos',
    'tres',
    'cuatro',
    'cinco',
    'seis',
    'siete',
    'ocho',
    'nueve',
    'diez',
    'once',
    'doce',
    'trece',
    'catorce',
    'quince',
    'dieciséis',
    'diecisiete',
    'dieciocho',
    'diecinueve',
    'veinte',
    'veintiuno',
    'veintidós',
    'veintitrés',
    'veinticuatro',
    'veinticinco',
    'veintiséis',
    'veintisiete',
    'veintiocho',
    'veintinueve',
)
_ES_TENS = {
    3: 'treinta',
    4: 'cuarenta',
    5: 'cincuenta',
    6: 'sesenta',
    7: 'setenta',
    8: 'ochenta',
    9: 'noventa',
}
_ES_HUNDREDS = {
    2: 'doscientos',
    3: 'trescientos',
    4: 'cuatrocientos',
    5: 'quinientos',
    6: 'seiscientos',
    7: 'setecientos',
    8: 'ochocientos',
    9: 'novecientos',
}
_ES_SCALE = {
    1: 'millón',
    2: 'billón',
    3: 'trillón',
    4: 'cuatrillón',
    5: 'quintillón',
    6: 'sextillón',
    7: 'septillón',
    8: 'octillón',
    9: 'nonillón',
    10: 'decillón',
    11: 'undecillón',
    12: 'duodecillón',
    13: 'tredecillón',
    14: 'tetradecillón',
    15: 'quindecillón',
    16: 'sexdecillón',
    17: 'septidecillón',
    18: 'octodecillón',
    19: 'novendecillón',
    20: 'vigintillón',
    30: 'trigintillón',
    40: 'cuadragintillón',
    100: 'centillón',
}

_EN_UNITS = (
    'zero',
    'one',
    'two',
    'three',
    'four',
    'five',
    'six',
    'seven',
    'eight',
    'nine',
    'ten',
    'eleven',
    'twelve',
    'thirteen',
    'fourteen',
    'fifteen',
    'sixteen',
    'seventeen',
    'eighteen',
    'nineteen',
)
_EN_TENS = {
    2: 'twenty',
    3: 'thirty',
    4: 'forty',
    5: 'fifty',
    6: 'sixty',
    7: 'seventy',
    8: 'eighty',
    9: 'ninety',
}
_EN_SCALE = {
    1: 'thousand',
    2: 'million',
    3: 'billion',
    4: 'trillion',
    5: 'quadrillion',
    6: 'quintillion',
    7: 'sextillion',
    8: 'septillion',
    9: 'octillion',
    10: 'nonillion',
    11: 'decillion',
    12: 'undecillion',
    13: 'duodecillion',
    14: 'tredecillion',
    15: 'quattuordecillion',
    16: 'quindecillion',
    17: 'sexdecillion',
    18: 'septendecillion',
    19: 'octodecillion',
    20: 'novemdecillion',
    21: 'vigintillion',
    31: 'trigintillion',
    41: 'quadragintillion',
    51: 'quinquagintillion',
    61: 'sexagintillion',
    71: 'septuagintillion',
    81: 'octogintillion',
    91: 'nonagintillion',
    101: 'centillion',
}

_DIGIT_WORDS = {'es': _ES_UNITS[:10], 'en': _EN_UNITS[:10]}
_DECIMAL_WORD = {'es': 'coma', 'en': 'point'}
# (thousands separator, decimal separator) per language
_SEPARATORS = {'es': ('.', ','), 'en': (',', '.')}
# Languages without their own converter go through num2words (integers only).
# num2words' Amharic converter never returns for 7+ digit numbers (exponential
# recursion), so it stays out. Other errors fail fast and fall back to digits.
_NUM2WORDS_UNUSABLE = frozenset({'am'})
SUPPORTED_LANGUAGES = (
    frozenset(code.split('_')[0] for code in CONVERTER_CLASSES)
    - _NUM2WORDS_UNUSABLE
)

_TOKEN = regex.compile(
    r'(?P<raw>\\[0-9]+)'
    r'|(?P<skip>https?://\S+|www\.\S+|```.*?```|`[^`\n]*`|<[^<>\s]*>)'
    r'|(?<![\w.,\\])(?P<num>[0-9]+(?:[.,][0-9]+)*)(?!\w)',
    flags=regex.DOTALL,
)


def spell_out_numbers(
    text: str,
    lang: str,
    *,
    fits: Callable[[str], bool] | None = None,
) -> str:
    """Replace numbers in ``text`` with their spoken form in ``lang``.

    ``\\123`` is read digit by digit and loses its backslash. URLs, code spans,
    Discord markup and digits glued to letters (``mp3``, ``a1``) are left alone.

    When ``fits`` is given and rejects the spelled text (provider input limit),
    the digits are kept as written instead of spelled out.
    """
    spelled = _substitute(text, lang, spell=True)
    if fits is None or fits(spelled):
        return spelled
    return _substitute(text, lang, spell=False)


def _substitute(text: str, lang: str, *, spell: bool) -> str:
    spell = spell and lang in SUPPORTED_LANGUAGES

    def _replace(match: regex.Match[str]) -> str:
        if match.group('raw') is not None:
            digits = match.group('raw')[1:]
            return _spell_digits(digits, lang) if spell else digits
        if match.group('skip') is not None or not spell:
            return match.group(0)
        return _spell_token(match.group('num'), lang)

    return _TOKEN.sub(_replace, text)


def _spell_token(token: str, lang: str) -> str:
    if lang not in _SEPARATORS:
        return _spell_integer(token, lang) if token.isdigit() else token
    split = _split_number(token, lang)
    if split is None:
        return token
    integer, fraction = split
    words = _spell_integer(integer, lang)
    if fraction is None:
        return words
    return f'{words} {_DECIMAL_WORD[lang]} {_spell_fraction(fraction, lang)}'


def _split_number(token: str, lang: str) -> tuple[str, str | None] | None:
    thousands, decimal = _SEPARATORS[lang]
    if decimal not in token and _is_grouped(token, thousands):
        return token.replace(thousands, ''), None
    for separator in (decimal, thousands):
        if token.count(separator) == 1:
            head, fraction = token.split(separator)
            if _is_grouped(head, thousands):
                return head.replace(thousands, ''), fraction
    return None


def _is_grouped(text: str, thousands: str) -> bool:
    parts = text.split(thousands)
    if len(parts) == 1:
        return True
    return 1 <= len(parts[0]) <= 3 and all(len(p) == 3 for p in parts[1:])


def _spell_integer(digits: str, lang: str) -> str:
    significant = digits.lstrip('0') or '0'
    if significant == '0':
        return _digit_words(lang)[0]
    words = _cardinal(int(significant), lang)
    if words is not None:
        return words
    return _spell_digits(digits, lang)


def _spell_fraction(digits: str, lang: str) -> str:
    if len(digits) <= 2 and digits[0] != '0':
        return _cardinal(int(digits), lang) or ''
    return _spell_digits(digits, lang)


def _spell_digits(digits: str, lang: str) -> str:
    words = _digit_words(lang)
    return ' '.join(words[int(d)] for d in digits)


@cache
def _digit_words(lang: str) -> tuple[str, ...]:
    if lang in _DIGIT_WORDS:
        return _DIGIT_WORDS[lang]
    return tuple(num2words(d, lang=lang) for d in range(10))


def _cardinal(n: int, lang: str) -> str | None:
    if lang in _CARDINAL:
        return _CARDINAL[lang](n)
    try:
        return num2words(n, lang=lang)
    except Exception:
        # num2words raises a different error class per language (OverflowError,
        # KeyError, NotImplementedError, NumberTooLargeError, ...). Digits instead.
        return None


def _groups(n: int, width: int) -> list[tuple[int, int]]:
    """Non-zero base-10**width groups of ``n`` as (group index, value)."""
    base = 10**width
    out: list[tuple[int, int]] = []
    index = 0
    while n:
        n, value = divmod(n, base)
        if value:
            out.append((index, value))
        index += 1
    return out


def _cardinal_es(n: int) -> str:
    parts: list[tuple[str, bool]] = []
    for index, value in _groups(n, 6):
        if index == 0:
            parts.append((_es_chunk(value), False))
            continue
        name = _ES_SCALE.get(index)
        if name is None:
            power = f'diez elevado a {_cardinal_es(6 * index)}'
            text = power if value == 1 else f'{_es_chunk(value)} por {power}'
            parts.append((text, True))
            continue
        if value == 1:
            parts.append((f'un {name}', False))
        else:
            parts.append((
                f'{_apocope(_es_chunk(value))} {name[:-2]}ones',
                False,
            ))
    ordered = list(reversed(parts))
    out, previous_power = ordered[0]
    for text, is_power in ordered[1:]:
        out += ' más ' if is_power or previous_power else ' '
        out += text
        previous_power = is_power
    return out


def _cardinal_en(n: int) -> str | None:
    parts: list[str] = []
    for index, value in _groups(n, 3):
        if index == 0:
            parts.append(_en_below_1000(value))
            continue
        name = _EN_SCALE.get(index)
        if name is None:
            return None
        parts.append(f'{_en_below_1000(value)} {name}')
    return ' '.join(reversed(parts))


_CARDINAL = {'es': _cardinal_es, 'en': _cardinal_en}


def _es_chunk(n: int) -> str:
    """Spanish 1..999999, with "mil" for thousands."""
    if n < 1000:
        return _es_below_1000(n)
    thousands, rest = divmod(n, 1000)
    head = (
        'mil'
        if thousands == 1
        else f'{_apocope(_es_below_1000(thousands))} mil'
    )
    return head if rest == 0 else f'{head} {_es_below_1000(rest)}'


def _es_below_1000(n: int) -> str:
    if n < 30:
        return _ES_UNITS[n]
    if n < 100:
        tens, unit = divmod(n, 10)
        if unit == 0:
            return _ES_TENS[tens]
        return f'{_ES_TENS[tens]} y {_ES_UNITS[unit]}'
    hundreds, rest = divmod(n, 100)
    if hundreds == 1 and rest == 0:
        return 'cien'
    head = 'ciento' if hundreds == 1 else _ES_HUNDREDS[hundreds]
    return head if rest == 0 else f'{head} {_es_below_1000(rest)}'


def _apocope(text: str) -> str:
    """Shorten a trailing "uno" before a noun: veintiuno -> veintiún, treinta y uno -> treinta y un."""
    if text.endswith('veintiuno'):
        return text[:-3] + 'ún'
    if text.endswith(' uno'):
        return text[:-1]
    return text


def _en_below_1000(n: int) -> str:
    if n < 20:
        return _EN_UNITS[n]
    if n < 100:
        tens, unit = divmod(n, 10)
        if unit == 0:
            return _EN_TENS[tens]
        return f'{_EN_TENS[tens]}-{_EN_UNITS[unit]}'
    hundreds, rest = divmod(n, 100)
    head = f'{_EN_UNITS[hundreds]} hundred'
    return head if rest == 0 else f'{head} {_en_below_1000(rest)}'
