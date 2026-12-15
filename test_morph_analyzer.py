"""Integration checks against the Khakas Forth parser."""

import json
import re
import subprocess
import sys
import unittest

from morph_analyzer import DEFAULT_REPO, analyze_words


def segmentation(analysis):
    # Same choice of stem or headword as check-result in khakas/test.fs.
    stem = analysis["stem"]
    if stem not in analysis["dictionary_stems"]:
        stem = analysis["lemma"]
    return "+".join([stem, *filter(None, analysis["affixes"].split("-"))])


class MorphAnalyzerTests(unittest.TestCase):
    def test_gentest(self):
        pattern = re.compile(
            r'^T\{\s+S" ([^"]+)"\s*(headword\?)?\s*S" ([^"]+)"\s+'
            r'parse-test(-found)?\s+->\s+(TRUE|FALSE|\d+)\s+\}T'
        )
        cases = []
        for line in (DEFAULT_REPO / "khakas/gentest.fs").read_text(encoding="utf-8").splitlines():
            if line.startswith("T{"):
                match = pattern.match(line)
                self.assertIsNotNone(match, line)
                cases.append(match.groups())
        self.assertTrue(cases)
        words = list(dict.fromkeys(case[2] for case in cases))
        results = {r["word"]: r["analyses"] for r in analyze_words(words)}
        for expected, headword, word, count, value in cases:
            with self.subTest(word=word, expected=expected):
                found = sum(
                    (a["lemma"] if headword else segmentation(a)) == expected
                    for a in results[word]
                )
                if count:
                    self.assertEqual(found, int(value))
                else:
                    self.assertEqual(bool(found), value == "TRUE")

    def test_batch(self):
        words = ["а", "аал-кӱн", "аал-кӱннерде", "айдарға", "гражданнар",
                 " Аал\t", "ҷ", "ӌ", "x" * 255, "х" * 126 + "-а", "а"]
        rows = analyze_words(words)
        self.assertEqual([r["word"] for r in rows], words)
        self.assertEqual(rows[0], rows[-1])
        self.assertEqual({a["headword_number"] for a in rows[0]["analyses"]}, {1, 2})
        self.assertEqual(rows[1]["analyses"][0]["entry_id"], 8)
        self.assertIn("аал-кӱн+нер+де", map(segmentation, rows[2]["analyses"]))
        self.assertIn({"айд", "айт"}, [set(a["dictionary_stems"]) for a in rows[3]["analyses"]])
        self.assertIn("гражданин", [a["lemma"] for a in rows[4]["analyses"]])
        self.assertEqual(rows[8]["analyses"], [])

    def test_protocol_limits(self):
        self.assertEqual(analyze_words([]), [])
        for word in ("", "а\r", "а\nб", "і" * 128):
            with self.subTest(word=word), self.assertRaises(ValueError):
                analyze_words([word])

    def test_cli_json(self):
        output = subprocess.check_output(
            [sys.executable, str(DEFAULT_REPO / "morph_analyzer.py"), "--", "кізілерге", "-ох"],
            cwd=DEFAULT_REPO.parent,
        )
        first, second = json.loads(output)
        a = next(a for a in first["analyses"] if a["lemma"] == "кізі")
        self.assertEqual([a["entry_id"], a["pos"], a["gloss"]], [3806, "n", "человек"])
        self.assertEqual(list(filter(None, a["tags"].split("-"))), ["Pl", "Dat"])
        self.assertEqual(second["word"], "-ох")


if __name__ == "__main__":
    unittest.main()
