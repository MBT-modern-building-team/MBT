"""Zamiana surowej treści artykułu z CMS na bloki: nagłówki, akapity, wypunktowania.

Treści bywają trzech rodzajów:
- z enterami (posty z social mediów, nowe artykuły) — entery wyznaczają akapity,
- jeden ciąg ze śladami wklejania (``&nbsp;``) — spacja nierozdzielająca przed
  wielką literą wyznacza koniec akapitu albo nagłówka,
- jeden ciąg bez niczego — akapity po kilka zdań.

Tekst nigdy nie jest cięty w środku zdania. Emotki są usuwane przy wyświetlaniu
(w bazie zostają), a linie nimi wypunktowane stają się zwykłą listą.
"""
import html
import re

NBSP = '\xa0'
UPPER = 'A-ZĄĆĘŁŃÓŚŹŻÁÄČĎÉĚÍĹĽŇÔŘŠŤÚŮÝŽÖÜŐŰ'

HEADING_MAX = 110      # nagłówek w tekście jednym ciągiem
LINE_HEADING_MAX = 90  # nagłówek w osobnej linii
PARA_TARGET = 450      # docelowa długość sztucznie tworzonego akapitu
PARA_LIMIT = 900       # dłuższe akapity dzielimy na zdania

_EMOJI = re.compile(
    '[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u2300-\u23FF'
    '\u2934\u2935\uFE0F\u200D\u20E3]+')
LIST_MARKERS = '•●▪◾◼▸►–—-*🔹🔸✅✔☑'
LIST_ITEM_MAX = 220    # dłuższa linia z emotką to akapit, nie punkt listy
_TAG_BREAK = re.compile(r'<\s*(?:br\s*/?|/p|/div|/li|/h[1-6])\s*>', re.I)
_TAG = re.compile(r'</?[a-zA-Z][^>]*>')
_NBSP_BREAK = re.compile(rf'(?<=[^ \xa0:] )\xa0+(?=[{UPPER}])')
_NUMBERED_BREAK = re.compile(rf'(?<=[.!?”"]) +(?=\d\. [{UPPER}])')
_SENTENCE_END = re.compile(rf'(?<=[.!?…])(?<!\b\d\.)(?<!\b\d\d\.) +(?=[{UPPER}„"])')


def _clean(text):
    text = (text or '').replace('\r\n', '\n').replace('\r', '\n')
    text = _TAG.sub(' ', _TAG_BREAK.sub('\n', text))
    return html.unescape(text).strip()


def _squash(text):
    return re.sub(r'[ \t\xa0]+', ' ', text).strip()


def _group_sentences(text):
    """Dzieli długi akapit na kilka krótszych, wyłącznie na granicach zdań."""
    if len(text) <= PARA_LIMIT:
        return [text]
    groups, current = [], ''
    for sentence in _SENTENCE_END.split(text):
        current = f'{current} {sentence}' if current else sentence
        if len(current) >= PARA_TARGET:
            groups.append(current)
            current = ''
    if current:
        # krótka końcówka zostaje przy poprzednim akapicie
        if groups and len(current) < PARA_TARGET // 3:
            groups[-1] += f' {current}'
        else:
            groups.append(current)
    return groups


def strip_emoji(value):
    """Usuwa emotki razem ze spacjami, które po nich zostają."""
    if not value:
        return value or ''
    cleaned = _EMOJI.sub('', value)
    if cleaned == value:
        return value
    cleaned = re.sub(r'[ \t]{2,}', ' ', cleaned)
    return re.sub(r'(?m)^[ \t]+|[ \t]+$', '', cleaned)


def _starts_with_symbol(line):
    return bool(line) and (line[0] in LIST_MARKERS or bool(_EMOJI.match(line)))


def _is_list_item(lines, i):
    """Punktor albo emotka otwierająca krótką linię w serii co najmniej dwóch."""
    line = lines[i]
    if not _starts_with_symbol(line):
        return False
    if line[0] in LIST_MARKERS:
        return True
    neighbours = lines[max(i - 1, 0):i] + lines[i + 1:i + 2]
    return len(line) <= LIST_ITEM_MAX and any(
        _starts_with_symbol(n) and len(n) <= LIST_ITEM_MAX for n in neighbours)


def _from_lines(text):
    lines = [_squash(line) for line in text.split('\n')]
    blocks = []
    for i, line in enumerate(lines):
        if not line:
            continue
        after_blank = i == 0 or not lines[i - 1]
        has_body = i + 1 < len(lines) and bool(lines[i + 1])
        if _is_list_item(lines, i):
            blocks.append(('li', line.lstrip(LIST_MARKERS)))
        elif (after_blank and has_body and len(line) <= LINE_HEADING_MAX
                and not _starts_with_symbol(line) and line[-1] not in '.!:;,…'
                and 'http' not in line):
            blocks.append(('h', line))
        else:
            blocks.extend(('p', part) for part in _group_sentences(line))
    return blocks


def _from_blob(text):
    # "&nbsp;" jest już tu znakiem \xa0
    chunks = [c for c in (_squash(c) for c in _NBSP_BREAK.split(text)) if c]
    blocks = []
    for i, chunk in enumerate(chunks):
        followed_by_break = i < len(chunks) - 1
        heading = None
        if followed_by_break:
            if len(chunk) <= HEADING_MAX:
                blocks.append(('h', chunk))
                continue
            # nagłówek doklejony na końcu poprzedniego akapitu
            parts = _SENTENCE_END.split(chunk)
            tail = parts[-1]
            if len(parts) > 1 and len(tail) <= HEADING_MAX and tail[-1] not in '.!?…:':
                heading = tail
                chunk = chunk[:-len(tail)].strip()
        for section in _NUMBERED_BREAK.split(chunk):
            blocks.extend(('p', part) for part in _group_sentences(section))
        if heading:
            blocks.append(('h', heading))
    return blocks


def _key(text):
    return ''.join(ch for ch in text.casefold() if ch.isalnum())


def article_blocks(text, title=''):
    """Lista słowników ``{'type': 'h'|'p'|'li', 'text': str}``.

    Pierwsza linia powtarzająca tytuł (typowe dla postów z social mediów)
    jest pomijana.
    """
    text = _clean(text)
    if not text:
        return []
    blocks = _from_lines(text) if '\n' in text else _from_blob(text)
    blocks = [(kind, value) for kind, value in
              ((kind, _squash(strip_emoji(value))) for kind, value in blocks) if value]
    if len(blocks) > 1 and title and _key(blocks[0][1]) == _key(title):
        blocks = blocks[1:]
    return [{'type': kind, 'text': value} for kind, value in blocks]


def plain_body(blocks):
    """Treść bez nagłówków, jednym ciągiem — do zajawek i meta description."""
    return ' '.join(b['text'] for b in blocks if b['type'] != 'h')
