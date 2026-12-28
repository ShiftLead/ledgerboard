"""SPEC's grammar appendix against the grammar fixtures (target design §7.4, *Grammar*): every fixture in
``fixtures/grammar/cases.json`` is matched against the appendix's EBNF, and the EBNF's verdict must be the
module's, as ``fixtures/grammar/expected.json`` records it (the fixtures are the authority, the EBNF is
informative). Each production has at least one fixture the module accepts and one it refuses. A production's
optional ``differ`` strings are the differences SPEC's prose names: there the EBNF's verdict is not the module's.

The EBNF is read from SPEC.md's ```ebnf blocks and translated to a regular expression: the W3C notation
(``::=``, ``|``, ``?``, ``*``, ``+``, ``"…"``, ``[…]`` with ``^`` and ``#xN``, ``(…)``), with no recursion; its one
exclusion is a whole production ``x ::= y* - ( y* z y* )``, the runs of ``y`` that hold no ``z``.
This matcher is the test's own and never ships in the package."""

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

TOKEN_RE = re.compile(r'\s*(?:(?P<lit>"[^"]*"|\'[^\']*\')|(?P<cls>\[(?:[^\]\\]|\\.)*\])|(?P<hex>#x[0-9A-Fa-f]+)'
                      r'|(?P<name>[A-Za-z][\w-]*)|(?P<op>[|?*+()]))')

EXCLUDE_RE = re.compile(r"^(?P<x>[A-Za-z][\w-]*)\* - \( (?P=x)\* (?P<b>[A-Za-z][\w-]*) (?P=x)\* \)$")


def _cp(m: re.Match) -> str:
    return re.escape(chr(int(m.group(0)[2:], 16)))


def _cls(body: str) -> str:
    """A W3C character class as a Python one: `#xN` a code point, every other character itself."""
    neg = body.startswith("^")
    out, i = [], 1 if neg else 0
    while i < len(body):
        m = re.match(r"#x[0-9A-Fa-f]+", body[i:])
        if m:
            out.append(_cp(m))
            i += m.end()
        elif body[i] == "-" and 0 < i < len(body) - 1 and out:
            out.append("-")
            i += 1
        else:
            out.append(re.escape(body[i]))
            i += 1
    return "[" + ("^" if neg else "") + "".join(out) + "]"


def ebnf(spec: str) -> dict[str, str]:
    """Every production of SPEC's ```ebnf blocks: {name: its right-hand side}."""
    prods: dict[str, str] = {}
    for block in re.findall(r"^```ebnf\n(.*?)^```", spec, re.M | re.S):
        name = None
        for line in block.splitlines():
            m = re.match(r"^([A-Za-z][\w-]*)\s*::=\s*(.*)$", line)
            if m:
                name = m.group(1)
                assert name not in prods, f"{name} is defined twice"
                prods[name] = m.group(2)
            elif line.strip():
                assert name is not None, f"{line!r} stands before the first production"
                prods[name] += " " + line.strip()
    return prods


def regex(prods: dict[str, str], start: str) -> str:
    """The production `start` as one Python regular expression, every name it uses inlined."""
    done: dict[str, str] = {}

    def rhs(name: str, stack: tuple[str, ...]) -> str:
        if name in stack:
            raise ValueError(f"{name} is recursive: {' > '.join(stack + (name,))}")
        if name not in done:
            ex = EXCLUDE_RE.match(prods[name].strip())
            if ex:  # `x* - ( x* b x* )`: runs of x holding no b
                b = rhs(ex.group("b"), stack + (name,))
                done[name] = f"(?:(?!{b})(?:{rhs(ex.group('x'), stack + (name,))}))*"
                return done[name]
            toks = [m for m in TOKEN_RE.finditer(prods[name])]
            assert "".join(m.group(0) for m in toks).strip() == prods[name].strip(), f"{name}: cannot read it"
            out = []
            for m in toks:
                if m.group("lit"):
                    out.append("(?:" + re.escape(m.group("lit")[1:-1]) + ")")
                elif m.group("cls"):
                    out.append(_cls(m.group("cls")[1:-1]))
                elif m.group("hex"):
                    point = re.match(r"#x[0-9A-Fa-f]+", m.group("hex"))
                    assert point, f"{name}: {m.group('hex')} is no code point"
                    out.append(_cp(point))
                elif m.group("name"):
                    assert m.group("name") in prods, f"{name} uses {m.group('name')}, which is not defined"
                    out.append("(?:" + rhs(m.group("name"), stack + (name,)) + ")")
                else:
                    out.append(m.group("op"))
            done[name] = "".join(out)
        return done[name]

    return rhs(start, ())


def names_used(prods: dict[str, str], start: str) -> set[str]:
    seen, todo = set(), [start]
    while todo:
        n = todo.pop()
        if n not in seen:
            seen.add(n)
            todo += [m.group("name") for m in TOKEN_RE.finditer(prods[n]) if m.group("name")]
    return seen


# A v2 production that v3.x reads and no module function judges (v3.0 removed item_problem(), the open item line's
# judge): SPEC keeps its EBNF as the v2 line's description, and no fixture can hold the module's verdict on it.
V2_READ_ONLY = {"item-line"}


class Grammar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prods = ebnf((ROOT / "SPEC.md").read_text(encoding="utf-8"))
        cls.cases = json.loads((ROOT / "fixtures/grammar/cases.json").read_text(encoding="utf-8"))
        cls.expected = json.loads((ROOT / "fixtures/grammar/expected.json").read_text(encoding="utf-8"))

    def test_every_fixture_matches_as_the_module_reads_it(self):
        for start, groups in self.cases.items():
            r = re.compile(regex(self.prods, start), re.S)
            for prod, g in groups.items():
                agree = g["accept"] + g["refuse"]
                strings = agree + g.get("differ", [])
                self.assertEqual(len(strings), len(self.expected[start][prod]), f"{start} / {prod}: run fixtures/run.py")
                for i, (s, got) in enumerate(zip(strings, self.expected[start][prod], strict=True)):
                    with self.subTest(start=start, production=prod, fixture=s, differ=i >= len(agree)):
                        self.assertEqual(bool(r.fullmatch(s)) == got["accepted"], i < len(agree), got)

    def test_every_production_has_a_fixture_each_way(self):
        for start, groups in self.cases.items():
            self.assertEqual(set(groups), names_used(self.prods, start), f"{start}: the fixtures' productions")
            for prod in groups:
                n = len(groups[prod]["accept"])
                verdicts = [v["accepted"] for v in self.expected[start][prod]][:n + len(groups[prod]["refuse"])]
                self.assertTrue(n and len(verdicts) > n, f"{start} / {prod}: one fixture each way")
                self.assertEqual(verdicts, [True] * n + [False] * (len(verdicts) - n),
                                 f"{start} / {prod}: the module's verdict is what the fixture says")

    def test_every_start_has_fixtures(self):
        starts = {n for n in self.prods if not any(n in names_used(self.prods, o) for o in self.prods if o != n)}
        self.assertEqual(starts - V2_READ_ONLY, set(self.cases))

    def test_the_appendix_names_what_no_fixture_checks(self):
        """The appendix claims fixture coverage only for what this test covers (TD-189). Its opening paragraph says
        of each start the test exempts that it has no fixtures and that the productions only it uses are unchecked,
        and each other production it names is one a fixtured start reaches. The note over an exempt start's block
        says the same, and names exactly the block's productions that a fixtured start reaches."""
        spec = (ROOT / "SPEC.md").read_text(encoding="utf-8")
        covered = set().union(*(names_used(self.prods, s) for s in self.cases))

        def named(prose: str) -> set[str]:
            return set(re.findall(r"`([A-Za-z][\w-]*)`", prose)) & set(self.prods)

        found = re.search(r"^\*\*The fixtures are the authority\*\*.*?(?=\n\n)", spec, re.M | re.S)
        assert found, "SPEC has no paragraph on the fixtures' authority"
        para = found.group(0)
        self.assertLessEqual(named(para) - V2_READ_ONLY, covered, "a production the appendix calls checked has fixtures")
        for start in sorted(V2_READ_ONLY):
            with self.subTest(start=start):
                opening = " ".join(para.split())
                self.assertRegex(opening, rf"\(`{start}`[^)]*\) has no fixtures")
                self.assertRegex(opening, rf"productions only `{start}` uses are a description no fixture checks")
                section = re.search(rf"\n### [^\n]*\n((?:(?!\n#|```).)*)```ebnf\n({start}\s+::=.*?)```", spec, re.S)
                assert section, f"SPEC has no section defining {start}"
                note, block = section.groups()
                self.assertIn(f"No fixture checks the productions only `{start}` uses", " ".join(note.split()))
                defined = set(ebnf(f"```ebnf\n{block}```\n"))
                self.assertEqual(named(note) - {start}, defined & covered,
                                 "the note names exactly the block's productions other grammars' fixtures check")


if __name__ == "__main__":
    unittest.main()
