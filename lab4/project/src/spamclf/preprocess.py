"""Czyszczenie tekstu. Funkcje bezstanowe: niczego nie uczą się z danych.

Reguły zaprojektowano wyłącznie na podstawie train.csv.
Wynik ma dwie linie: tokeny tematu (z prefiksem subj_) i tokeny treści.
"""
import html
import re
import unicodedata

LIST_TAGS = re.compile(r"\[(?:ilug(?:-social)?|satalk|sadev|spambayes|zzzzteana|s-t)\]", re.I)
LIST_NAMES = re.compile(r"\b(?:ilug|satalk)\b", re.I)

# Początek stopki listy dyskusyjnej; od tego miejsca tekst jest odcinany.
# Dopasowywane przed usunięciem znaków cytatu, więc cytowane stopki nie ucinają odpowiedzi.
FOOTER = re.compile(
    r"^(?:"
    r"--[ \t]*\n[ \t]*Irish Linux Users' Group"
    r"|Irish Linux Users' Group"
    r"|_{10,}[ \t]*\n[^\n]*mailing list"
    r"|-{10,}[ \t]*Yahoo! Groups Sponsor"
    r"|To unsubscribe from this group, send an email to:"
    r"|-{10,}[ \t]*\n[ \t]*This sf\.net email is sponsored by"
    r")",
    re.I | re.M,
)
# Najdłuższa stopka w train ma 11 linii. Dłuższy ogon to raczej treść niż stopka.
MAX_FOOTER_LINES = 15
RSS_HEADERS = re.compile(r"\A(?:\s*^(?:URL|Date):[^\n]*$)+", re.M)
QUOTE_MARKS = re.compile(r"^[ \t]*(?:>[ \t]*)+", re.M)
RECIPIENT = re.compile(r"[\w.+-]*@(?:[\w-]+\.)*taint\.org|\bzzzz\b", re.I)

SCRIPT_STYLE = re.compile(r"<(script|style)\b.*?</\1\s*>|<!--.*?-->", re.I | re.S)
LINK_TAG = re.compile(r"<[a-z][^<>]*?\b(?:href|src)\s*=[^<>]*>", re.I)
# Wykrzykniki na końcu adresu nie należą do niego: to osobne tokeny (K3).
URL = re.compile(r"\b(?:https?://|ftp://|www\.)[^\s<>\"']+?(?=!*(?:[\s<>\"']|$))", re.I)
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
TAG = re.compile(r"</?[a-z!][^<>]*>", re.I)
MONEY = re.compile(r"(?:[$£€]|\bUSD)\s?\d+(?:[.,]\d+)*", re.I)
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
TOKEN = re.compile(r"__(?:url|email|money|num)__|[^\W\d_]+(?:'[^\W\d_]+)*|!")


def split_subject(text):
    text = text.replace("\r\n", "\n")
    # BOM i puste znaki przed nagłówkiem oraz wielkość liter nie zmieniają jego znaczenia.
    first, _, body = text.lstrip("\ufeff \t\r\n").partition("\n")
    if first[: len("Subject:")].lower() == "subject:":
        return first[len("Subject:"):], body
    return "", text


def cut_footer(body):
    """Odcina stopkę tylko wtedy, gdy przed nią jest treść, a po niej niewiele linii."""
    for match in FOOTER.finditer(body):
        before, tail = body[: match.start()], body[match.start() :]
        if before.strip() and len(tail.rstrip().split("\n")) <= MAX_FOOTER_LINES:
            return before
    return body


def tokenize(text):
    return TOKEN.findall(text.lower())


def _join(subject, body):
    return " ".join("subj_" + t for t in tokenize(subject)) + "\n" + " ".join(tokenize(body))


def _normalize(part):
    part = SCRIPT_STYLE.sub(" ", part)
    part = LINK_TAG.sub(" __url__ ", part)
    part = URL.sub(" __url__ ", part)
    part = RECIPIENT.sub(" ", part)  # po URL, żeby nie rozciąć linku
    part = EMAIL.sub(" __email__ ", part)
    part = TAG.sub(" ", part)
    part = LIST_NAMES.sub(" ", part)
    part = MONEY.sub(" __money__ ", part)
    return NUMBER.sub(" __num__ ", part)


def clean(text):
    text = unicodedata.normalize("NFKC", html.unescape(text))
    subject, body = split_subject(text)
    subject = LIST_TAGS.sub(" ", subject)
    body = QUOTE_MARKS.sub("", RSS_HEADERS.sub("", cut_footer(body)))
    return _join(_normalize(subject), _normalize(body))


def raw_tokens(text):
    """Wariant bez czyszczenia (tylko do diagnostyki): ta sama tokenizacja."""
    return _join(*split_subject(text))


def analyze(document):
    """Unigramy i bigramy; bigram nie przekracza granicy temat/treść."""
    features = []
    for line in document.split("\n"):
        tokens = line.split()
        features += tokens
        features += [f"{a} {b}" for a, b in zip(tokens, tokens[1:])]
    return features
