"""Integration checks against the Khakas Forth parser."""

import json
import os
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
                 " Аал\t", "ҷ", "ӌ", "x" * 255, "х" * 126 + "-а"]
        # Original issue spellings, including ӊ, Latin i/k and Katanov's transcription.
        words.extend(["салғабаӊ", "килдi", "абаазымынаӊ", "kылыс-пыла",
                      "темнен-ӧг-ібіс-кен", "темненӧгібіскен",
                      "Чиңізіп", "Хазнағазына", "сӧӏӓп-кǟң-дӓк", "еттįркǟң", "а"])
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

    def test_native_features(self):
        plain, magn, short, plural = analyze_words(["хатығ", "хап-хатығлар", "узааң", "синееңер"])
        self.assertIsNone(plain["analyses"][0]["reduplication"])
        a = next(a for a in magn["analyses"] if "Pl" in a["tags"].split("-"))
        self.assertEqual(a["reduplication"], {"tag": "Magn", "prefix": "хап-"})
        self.assertEqual(a["morphonemes"].split("-")[14], "ЛАр")
        for row, entry, forms in [(short, 15316, {"Аң", "(А)Аң"}),
                                  (plural, 10688, {"АңАр", "(А)АңАр"})]:
            readings = row["analyses"]
            self.assertEqual(len(readings), len({json.dumps(x) for x in readings}))
            self.assertEqual({x["morphonemes"].strip("-") for x in readings
                              if x["entry_id"] == entry}, forms)

    def test_dictionary_variants(self):
        words = ["пырғыӌах", "чирі-суу", "чир-суу", "тӧзек-частығ", "сіт̲хатхан", "сіт_хатхан"]
        rows = analyze_words(words)
        self.assertEqual([a["entry_id"] for a in rows[0]["analyses"]], [21907])
        for row, entry in zip(rows[1:], [19767, 19767, 14341, 21534, 10980]):
            self.assertIn(entry, [a["entry_id"] for a in row["analyses"]], row["word"])

    def test_dictionary_has_no_exact_duplicates(self):
        seen = {}
        for line in (DEFAULT_REPO / "khakas/dict.fs").read_text(encoding="utf-8").splitlines():
            if line and line[0].isdigit():
                entry_id, article = line.split(maxsplit=1)
                if article in seen:
                    self.fail(f"Duplicate dictionary entries {seen[article]} and {entry_id}: {article}")
                seen[article] = entry_id

    def test_cli_json(self):
        output = subprocess.check_output(
            [sys.executable, str(DEFAULT_REPO / "morph_analyzer.py"), "--", "кізілерге", "-ох"],
            cwd=DEFAULT_REPO.parent,
            env={**os.environ, "LC_ALL": "C"},
        )
        first, second = json.loads(output)
        a = next(a for a in first["analyses"] if a["lemma"] == "кізі")
        self.assertEqual([a["entry_id"], a["pos"], a["gloss"]], [3806, "n", "человек"])
        self.assertEqual(list(filter(None, a["tags"].split("-"))), ["Pl", "Dat"])
        self.assertEqual(second["word"], "-ох")


# Regression cases from tuffnatty/suddenly. Check each reading independently.
# (issue, word, dictionary headword, ordered tags)
ISSUE_READINGS = [
    (265, "салғабаң", "саларға", "Past Q 2sg.br"),
    (264, "параӌых", "парарға", "Fut Vis"),
    (264, "полаӌых", "поларға", "Fut Vis"),
    (263, "харды", "харын", "3pos"),
    (263, "килді", "килін", "3pos"),
    (263, "алды", "алын", "3pos"),
    (263, "алдында", "алын", "3pos Loc"),
    (263, "орды", "орын", "3pos"),
    (262, "тимненӧгібіскен", "тимненерге", "Ass₁ Perf Past"),
    (262, "тимненіпӧгіскен", "тимненерге", "NF Ass₁ Perf1 Past"),
    (262, "тоозыптаабыстылар", "тоозарға", "NF Add₁ Perf RPast PredPl"),
    (261, "мунзурухмынаң", "мунзурух", "InstrDial"),
    (261, "абаазымынаң", "абаа", "3pos InstrDial"),
    (260, "адыблаң", "ат", "3pos InstrDial"),
    (260, "ипчізіблең", "ипчі", "3pos InstrDial"),
    (260, "мыныбла", "мыны", "InstrDial"),
    (260, "уйғубла", "уйғу", "InstrDial"),
    (260, "хылыспыла", "хылыс", "InstrDial"),
    (260, "айбылаң", "ай", "InstrDial"),
    (259, "чоохтабохтур", "чоохтирға", "NF Ass₁ PresKyz"),
    (258, "сығалыстар", "сығарға", "Imp.1plDial PredPl"),
    (257, "чеенох", "чирге", "Past AssDial"),
    (257, "идергох", "идерге", "Fut Dat AssDial"),
    (257, "энох", "эне", "AssDial"),
    (249, "идібізіңер", "идерге", "Perf Imp.2pl"),
    (248, "сығар", "сығарға", "Fut"),
    (245, "чиңчеткенін", "чиңерге", "NF Dur Past 3pos Acc"),
    (245, "чиңче", "чиңерге", "NF Pres"),
    (245, "чиңіп", "чиңерге", "CvP"),
    (245, "чиңіс", "чиңерге", "Rec NF"),
    (245, "чиңізіп", "чиңерге", "Rec CvP"),
    (245, "сыыс", "сыңарға", "Rec NF"),
    (245, "сыын", "сыңарға", "Refl NF"),
    (245, "тооп", "тоңарға", "CvP"),
    (245, "тооза", "тооза", ""),
    (245, "теен", "тирге", "Past"),
    (244, "кӱрдейісклеп", "кӱрдейерге", "Rec Distr CvP"),
    (199, "ізеең", "ізеңе", "2pos.sg"),
    (170, "арахпыс", "арах", "1pl"),
    (170, "анӌадаң", "анӌа", "Abl"),
    (170, "мынӌаға", "мынӌа", "Dat"),
    (169, "полабас", "поларға", "CvKac"),
    (165, "чададыр", "чадарға", "Gener"),
    (165, "пайыда", "пайирға", "Caus CvA"),
    (156, "хазнағазына", "хазнаға", "3pos Dat"),
    (124, "айланып", "айланарға", "CvP"),
    (124, "худаланчатчаң", "худалирға", "Refl NF Dur Hab"),
    (93, "уразы", "ура", "3pos"),
    (93, "аах-уухта", "аах-уух", "Loc"),
    (61, "таамым", "таам", "1pos.sg"),
    (61, "таамын", "таам", "3pos Acc"),
]


class IssueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        words = [word for _, word, _, _ in ISSUE_READINGS]
        words.extend(["мындалар", "чеендӧк", "чеендох", "енох", "Енох"])
        cls.analyses = {row["word"]: row["analyses"] for row in analyze_words(words)}
        cls.readings = {
            word: {
                (a["lemma"], " ".join(filter(None, a["tags"].split("-"))))
                for a in analyses
            }
            for word, analyses in cls.analyses.items()
        }

    def test_170_predicate_plural(self):
        self.assertIn(("мында", "PredPl"), self.readings["мындалар"])

    def test_170_no_nominal_plural(self):
        self.assertNotIn(("мында", "Pl"), self.readings["мындалар"])

    def test_245_no_reciprocal(self):
        self.assertNotIn(("тоңарға", "Rec CvA"), self.readings["тооза"])

    def test_245_noun(self):
        self.assertIn(("чиңіс", ""), self.readings["чиңіс"])

    def test_245_no_reflexive(self):
        self.assertFalse(any(lemma == "теңерге" and tags.startswith("Refl ")
                             for lemma, tags in self.readings["теен"]))

    def test_257_capital_e(self):
        self.assertNotIn(("эне", "AssDial"), self.readings["Енох"])

    def test_257_lowercase_e(self):
        self.assertNotIn(("эне", "AssDial"), self.readings["енох"])

    def test_257_cases_before_particle(self):
        for word, particle in [("чеендӧк", "Ass"), ("чеендох", "AssDial")]:
            for case in ("AccDial", "Loc"):
                with self.subTest(word=word, case=case):
                    self.assertIn(("чирге", f"Past {case} {particle}"), self.readings[word])

    def test_260_instrumental_homonyms(self):
        for word, expected, gloss in [("адыблаң", "ат+ы+блаң", "имя"),
                                      ("айбылаң", "ай+былаң", "месяц")]:
            with self.subTest(word=word):
                self.assertIn((expected, gloss), {
                    (segmentation(a), a["gloss"]) for a in self.analyses[word]
                })


def issue_reading_test(word, lemma, tags):
    def test(self):
        self.assertIn((lemma, tags), self.readings[word])

    return test


for issue, word, lemma, tags in ISSUE_READINGS:
    setattr(IssueTests, f"test_{issue}_{word}", issue_reading_test(word, lemma, tags))


if __name__ == "__main__":
    unittest.main()
