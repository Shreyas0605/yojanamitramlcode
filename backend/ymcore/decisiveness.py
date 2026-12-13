"""
Which unresolved requirements can still decide a scheme's eligibility.

The questionnaire must not ask a question that cannot change the verdict of any
scheme. `relevant_unknowns` in `logic` already drops unknowns sitting under a
decided sub-tree, but it keeps every unknown inside an *undecided* tree -- and
inside an undecided tree some unknowns are still irrelevant:

    all(A_met, any(B_met, C_unknown))   -> C is moot: B already satisfies the OR
    all(A_not_met, B_unknown)           -> B is moot: the scheme is already failed

This module answers the question exactly: given the current three-valued
statuses of a rule tree, which requirement ids appear in at least one *minimal*
set of requirements whose being MET would make the tree MET? A requirement that
appears in no such set cannot make the scheme eligible by being answered, so the
question about it is not asked.

A scheme whose analysis is not complete can never become Eligible through
answers, so it has no certificates: its questions are not asked either.
"""
from __future__ import annotations

from typing import Iterable, Optional

from .logic import MET, NA, NOT_MET, UNKNOWN, _req_id

_MAX_TERMS = 256


def _minimize(terms: Iterable[frozenset]) -> list[frozenset]:
    """Drop supersets: only minimal requirement sets are retained."""
    out: list[frozenset] = []
    for t in sorted(set(terms), key=len):
        if not any(o <= t for o in out):
            out.append(t)
    return out[:_MAX_TERMS]


def certificates(node, statuses: dict, *, na_neutral: bool = True) -> list[frozenset]:
    """
    Minimal sets of requirement ids whose being MET makes `node` MET.

    A leaf that is MET needs nothing; an UNKNOWN leaf needs itself; a NOT_MET
    leaf cannot be part of any successful set; NA is neutral under `all` but
    never satisfying under `any`.
    """
    rid = _req_id(node)
    if rid is not None:
        st = statuses.get(rid, UNKNOWN)
        if st == MET:
            return [frozenset()]
        if st == NA:
            return [frozenset()] if na_neutral else []
        if st == NOT_MET:
            return []
        return [frozenset({rid})]

    op = node.get("op", "all")
    items = node.get("items") or []
    if op == "any":
        terms: list[frozenset] = []
        for it in items:
            terms.extend(certificates(it, statuses, na_neutral=False))
        return _minimize(terms)

    product = [frozenset()]
    for it in items:
        sub = certificates(it, statuses, na_neutral=True)
        if not sub:
            return []
        product = _minimize(a | b for a in product for b in sub)
    return product or [frozenset()]


def deciding_requirements(tree, statuses: dict, *, can_be_eligible: bool = True) -> set[str]:
    """
    Requirement ids that can still decide eligibility for this scheme.

    Empty when the scheme is already eligible (nothing left to ask), already
    ineligible (no answer can recover it), or cannot become eligible from the
    current analysis (review-required / incomplete extraction).
    """
    if not can_be_eligible:
        return set()
    try:
        certs: Optional[list[frozenset]] = certificates(tree, statuses)
    except RecursionError:
        return set()
    if not certs:
        return set()
    out: set[str] = set()
    for c in certs:
        out |= c
    return out
