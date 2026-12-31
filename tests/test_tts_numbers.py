"""Number-to-words for TTS (Spanish long scale, English short scale)."""

from __future__ import annotations

import pytest
from num2words import num2words

from misarmy_talkbot.core.playback.tts.numbers import spell_out_numbers


@pytest.mark.parametrize(
    ('text', 'lang', 'expected'),
    [
        ('2026', 'es', 'dos mil veintiséis'),
        ('2026', 'en', 'two thousand twenty-six'),
        ('21000', 'es', 'veintiún mil'),
        ('1000000', 'es', 'un millón'),
        ('21000000', 'es', 'veintiún millones'),
        ('1000000000', 'es', 'mil millones'),
        ('1000000000000', 'es', 'un billón'),
        ('121', 'es', 'ciento veintiuno'),
        ('101000', 'es', 'ciento un mil'),
        ('100', 'es', 'cien'),
        ('1000000000001', 'en', 'one trillion one'),
        ('1000', 'en', 'one thousand'),
        ('3,14', 'es', 'tres coma catorce'),
        ('3.14', 'en', 'three point fourteen'),
        ('3,141', 'es', 'tres coma uno cuatro uno'),
        ('1.000', 'es', 'mil'),
        ('1,000', 'en', 'one thousand'),
        ('007', 'es', 'siete'),
    ],
)
def test_spells_numbers(text: str, lang: str, expected: str) -> None:
    assert spell_out_numbers(text, lang) == expected


def test_backslash_keeps_digits_and_drops_backslash() -> None:
    assert spell_out_numbers(r'\2026', 'es') == '2026'
    assert spell_out_numbers(r'\2026', 'en') == '2026'


@pytest.mark.parametrize(
    'text',
    [
        'mp3',
        'a1',
        'https://example.com/2026',
        '`2026`',
        '<@354114876526034944>',
        '<t:1767225600:R>',
    ],
)
def test_skips_urls_code_and_markup(text: str) -> None:
    assert spell_out_numbers(text, 'es') == text


@pytest.mark.parametrize(
    ('text', 'lang', 'expected'),
    [
        ('2026', 'fr', 'deux mille vingt-six'),
        ('1000000', 'de', 'eine Million'),
        ('1000000000', 'it', 'un miliardo'),
        ('1000000000000', 'pt', 'um bilião'),
        ('2026', 'nl', 'tweeduizendzesentwintig'),
    ],
)
def test_num2words_languages_spell_integers(
    text: str, lang: str, expected: str
) -> None:
    assert spell_out_numbers(text, lang) == expected


def test_num2words_languages_leave_decimals_as_digits() -> None:
    assert spell_out_numbers('3,14', 'fr') == '3,14'


@pytest.mark.parametrize(
    ('lang', 'exponent'),
    [
        ('ca', 27),  # OverflowError
        ('pl', 126),  # KeyError
        ('it', 126),  # NotImplementedError
        ('bn', 606),  # NumberTooLargeError
    ],
)
def test_num2words_failure_falls_back_to_digits(
    lang: str, exponent: int
) -> None:
    digits = '1' + '0' * exponent
    expected = ' '.join(num2words(int(d), lang=lang) for d in digits)
    assert spell_out_numbers(digits, lang) == expected


def test_unsupported_language_is_untouched() -> None:
    assert spell_out_numbers('2026', 'ga') == '2026'


def test_amharic_stays_digits_because_num2words_hangs() -> None:
    assert spell_out_numbers('1234567', 'am') == '1234567'


def test_centillon_is_named() -> None:
    assert spell_out_numbers('1' + '0' * 600, 'es') == 'un centillón'
    assert spell_out_numbers('1' + '0' * 303, 'en') == 'one centillion'


@pytest.mark.parametrize(
    ('text', 'expected'),
    [
        ('1' + '0' * 126, 'diez elevado a ciento veintiséis'),
        ('2' + '0' * 126, 'dos por diez elevado a ciento veintiséis'),
        (
            '234567' + '0' * 116 + '2026000000',
            'doscientos treinta y cuatro mil quinientos sesenta y siete '
            'por diez elevado a ciento veintiséis más '
            'dos mil veintiséis millones',
        ),
        ('1' + '0' * 606, 'diez elevado a seiscientos seis'),
    ],
)
def test_unnamed_scale_reads_as_power_of_ten(text: str, expected: str) -> None:
    assert spell_out_numbers(text, 'es') == expected


def test_unnamed_scale_above_centillon_reads_as_power() -> None:
    assert spell_out_numbers('9' * 607, 'es').startswith(
        'nueve por diez elevado a seiscientos seis '
    )


def test_spelled_text_within_limit_is_kept() -> None:
    assert spell_out_numbers('tengo 2026', 'es', fits=lambda _: True) == (
        'tengo dos mil veintiséis'
    )


def test_whole_text_falls_back_to_digits_when_spelled_does_not_fit() -> None:
    text = r'tengo 2026 y \123'
    assert spell_out_numbers(text, 'es', fits=lambda _: False) == (
        'tengo 2026 y 123'
    )
