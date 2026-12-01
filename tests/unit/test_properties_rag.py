"""Property tests for RAG and chat bugs that were fixed once and must stay fixed.

Each test states the general rule a past bug broke, over generated inputs,
rather than the single question that exposed it.
"""

from __future__ import annotations

import datetime
import re

from hypothesis import given, settings
from hypothesis import strategies as st

from api.departments_data import DEPT_NAMES
from rag.chain.llm_router import _CLAIM_PREFILTER
from rag.chain.retriever import detect_notable_deputy
from rag.chain.sql_router import CODE_TO_DEPT_NAME, _fmt_deputy_by_department, normalize_text
from rag.pipeline.chunker import dept_preposition, deputy_identity

PROPERTY = settings(max_examples=200, deadline=None)

departments = st.sampled_from(sorted((code, DEPT_NAMES[code]) for code in CODE_TO_DEPT_NAME))
names = st.from_regex(r"[A-Z][a-zé]{2,10} [A-Z][a-zé]{2,10}", fullmatch=True)


@PROPERTY
@given(departments, st.lists(names, min_size=1, max_size=5))
def test_department_answer_names_its_own_code_and_preposition(department, deputies):
    """MON-235: a department answer gives that department's code and article.

    For any department the router answers about, stored under the name
    ingestion writes, the answer names it with the preposition the chunker uses
    and ends with its own code.
    """
    code, name = department
    rows = [{"department": name, "full_name": d, "party": None} for d in deputies]
    first_line = _fmt_deputy_by_department(rows).splitlines()[0]
    prep = dept_preposition(name)
    sep = "" if prep.endswith("'") else " "
    assert first_line.startswith(f"{len(rows)} député(s) {prep}{sep}{name} ")
    assert first_line.endswith(f"(département {code}) :")


@PROPERTY
@given(
    names,
    departments,
    st.one_of(st.none(), st.dates(datetime.date(2024, 7, 8), datetime.date(2027, 6, 30))),
)
def test_a_departed_deputy_is_never_described_as_sitting(name, department, mandate_end):
    """GH #674: a chunk about a former deputy says so, with the end date.

    For any deputy, the identity sentence is in the present tense exactly when
    the mandate has no end date, and otherwise carries that date.
    """
    sentence = deputy_identity(name, department[1], "Groupe A", mandate_end)
    if mandate_end is None:
        assert f"{name} est député(e)" in sentence
    else:
        assert "est député(e)" not in sentence
        assert mandate_end.strftime("%d/%m/%Y") in sentence


last_names = st.sampled_from(["Bardella", "Attal", "Ruffin", "Panot", "Faure", "Ciotti"])
filler = st.from_regex(r"[a-z]{1,8}", fullmatch=True)


@st.composite
def question_about(draw):
    last = draw(last_names)
    words = draw(st.lists(filler, max_size=6))
    mode = draw(st.sampled_from(["word", "inside", "absent", "first_name"]))
    lowered = last.lower()
    if mode == "word":
        words.insert(draw(st.integers(0, len(words))), last)
    elif mode == "inside":
        words.insert(
            draw(st.integers(0, len(words))),
            draw(filler) + lowered + draw(st.one_of(st.just(""), filler)),
        )
    elif mode == "first_name":
        words.insert(draw(st.integers(0, len(words))), "Jordan")
    return " ".join(words), last


@PROPERTY
@given(question_about())
def test_notable_deputy_matches_a_whole_last_name_only(case):
    """A notable deputy is detected by their whole last name, never by a fragment.

    For any question, the deputy is detected exactly when their last name
    appears as a word of its own; a word containing it, or their first name
    alone, does not count.
    """
    question, last = case
    notable = {"PA1": f"Jordan {last}"}
    tokens = re.findall(r"\w+", question.lower())
    expected = "PA1" if last.lower() in tokens else None
    assert detect_notable_deputy(question, notable) == expected


subjects = st.sampled_from(["il", "elle", "les députés", "le groupe", "Mme Panot", "ils"])
apostrophes = st.sampled_from(["'", "\u2019"])


@st.composite
def abstention_claim(draw):
    subject = draw(subjects)
    quote = draw(apostrophes)
    if draw(st.booleans()):
        verb = draw(st.sampled_from(["abstient", "abstiennent"]))
        negation = draw(st.sampled_from(["", "ne "]))
        tail = draw(st.sampled_from(["", " pas", " jamais", " toujours"]))
        return f"{subject} {negation}s{quote}{verb}{tail}"
    auxiliary = draw(st.sampled_from(["est", "sont", "était", "étaient"]))
    reflexive = f"s{quote}" if draw(st.booleans()) else "se "
    negation = draw(st.sampled_from(["", "ne "]))
    adverb = draw(st.sampled_from(["", "pas ", "jamais ", "toujours "]))
    ending = draw(st.sampled_from(["", "e", "s", "es"]))
    return f"{subject} {negation}{reflexive}{auxiliary} {adverb}abstenu{ending}"


@PROPERTY
@given(abstention_claim(), st.text(st.characters(categories=("Ll", "Zs")), max_size=30))
def test_claim_prefilter_sees_every_abstention_claim(claim, rest):
    """MON-133: every way French writes "abstained" reaches the claim classifier.

    For any subject, elided or not, in the present or a compound past, negated
    or with an adverb between the auxiliary and the participle, the
    deterministic prefilter lets the sentence through.
    """
    assert _CLAIM_PREFILTER.search(normalize_text(f"{claim} {rest}"))
