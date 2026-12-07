"""Przykłady napisane przed implementacją; oczekiwania wynikają z planu (K1-K4)."""
import re

import pytest

from spamclf import io
from spamclf.preprocess import analyze, clean


def split(text):
    subject, body = clean(text).split("\n")
    return subject.split(), body.split()


def test_list_tag_footer_and_exclamation():
    text = (
        "Subject: [ILUG] FREE money!!!\n\n"
        'Click <a href="http://win.example.com/x9">here</a> to claim $5,000 today!\n'
        "-- \nIrish Linux Users' Group: ilug@linux.ie\n"
        "List maintainer: listmaster@linux.ie\n"
    )
    subject, body = split(text)
    assert subject == ["subj_free", "subj_money", "subj_!", "subj_!", "subj_!"]
    assert body == ["click", "__url__", "here", "to", "claim", "__money__", "today", "!"]


def test_entities_email_numbers_and_html():
    _, body = split("Subject: x\n\n<b>Call</b> 1534 or <bob@site.com> &#8220;now&#8221; http://a.b/c")
    assert body == ["call", "__num__", "or", "__email__", "now", "__url__"]


def test_rss_headers_quotes_and_recipient():
    text = (
        "Subject: Re: zzzz, hello\n\n"
        "URL: http://x.org/a\nDate: 2002-10-05T21:33:22-05:00\n\n"
        "> > quoted words\nzzzz@spamassassin.taint.org reply\n"
    )
    subject, body = split(text)
    assert subject == ["subj_re", "subj_hello"]
    assert body == ["quoted", "words", "reply"]


def test_other_list_footers_are_removed():
    for footer in (
        "_______________________________________________\nRPM-List mailing list <a@b.net>\nhttp://l.net/x",
        "------------------------ Yahoo! Groups Sponsor ---------------------~-->\n4 DVDs Free",
        "To unsubscribe from this group, send an email to:\nx-unsubscribe@egroups.com",
    ):
        assert split(f"Subject: x\n\nreal content\n\n{footer}\n")[1] == ["real", "content"]


def test_separator_inside_spam_content_is_kept():
    _, body = split("Subject: x\n\n------------\nRemoval Instructions:\nbuy")
    assert body == ["removal", "instructions", "buy"]


def test_bigrams_do_not_cross_subject_body_boundary():
    features = analyze(clean("Subject: big offer\n\nbuy now"))
    assert "subj_big subj_offer" in features and "buy now" in features
    assert "subj_offer buy" not in features


def test_train_has_no_known_artifacts_and_no_empty_messages():
    train, _ = io.load_verified()
    for text in train.text:
        cleaned = clean(text)
        assert cleaned.strip()
        assert not re.search(r"ilug|satalk|\bzzzz\b|taint", cleaned)


def test_recipient_inside_url_leaves_no_residue():
    _, body = split("Subject: x\n\nleave http://q.com/t/?zzzz@spamassassin.taint.org%7C17 now")
    assert body == ["leave", "__url__", "now"]


# Testy regresyjne błędów znalezionych w przeglądzie (Lab 4).

MARKER = "To unsubscribe from this group, send an email to:"


def test_footer_marker_without_preceding_content_keeps_body():
    _, body = split(f"Subject: x\n\n{MARKER}\nclick here")
    assert body[-2:] == ["click", "here"]


def test_footer_marker_followed_by_long_text_keeps_body():
    tail = "\n".join(["buy now"] * 20)
    _, body = split(f"Subject: x\n\nhello\n{MARKER}\n{tail}")
    assert body.count("buy") == 20


@pytest.mark.parametrize("prefix", ["Subject:", "subject:", "SUBJECT:", "\nSubject:", "﻿Subject:", "  Subject:"])
def test_subject_header_variants_are_equivalent(prefix):
    assert clean(f"{prefix} big offer\n\nbuy now") == clean("Subject: big offer\n\nbuy now")


def test_exclamation_after_url_is_kept():
    _, body = split("Subject: x\n\nbuy at http://a.com!! now http://b.com/x!y")
    assert body == ["buy", "at", "__url__", "!", "!", "now", "__url__"]
