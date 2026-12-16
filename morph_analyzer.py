"""Локальный морфологический разбор хакасских слов через suddenly."""

import argparse
import json
import os
import subprocess
from pathlib import Path


DEFAULT_REPO = Path(__file__).resolve().parent

FORTH = r"""
warnings off
s" ~+" fpath also-path
s" khakas" fpath also-path
: language-path s" khakas" ;
require debugging.fs
require parser.fs

[defined] .dstack [if]
  tries-region region-dispose
  : print-slots { stack -- }
    n-slots 1+ 1 do
      [char] - emit i stack formstack-slot type
    loop ;
  : print-features
    formform-morphonemic print-slots 9 emit
    .reduplication 9 emit
    dict-reduplication @ if guessed-stem drop reduplication-len @ type then ;
[else]
  : print-slots cstr-get type ;
  : print-features 9 emit 9 emit ;
[then]

create input-line 256 allot
create input-word 256 allot

: print-analysis { stem -- }
  stem stem-dict @ { entry }
  ." ANALYSIS" 9 emit
  entry dict-headword count type 9 emit
  guessed-stem type 9 emit
  stem stem-p-o-s .p-o-s 9 emit
  entry dict-id @ 0 .r 9 emit
  formname print-slots 9 emit
  formform print-slots 9 emit
  formflag print-slots 9 emit
  print-features 9 emit
  entry dict-headnum @ 0 .r 9 emit
  entry dict-flags @ 0 .r 9 emit
  entry dict-stems @ .strlist 9 emit
  entry dict-semgloss count type cr
  1 n-forms +! ;

' print-analysis is yield-stem
' noop is debug-bye

: parse-input ( -- )
  begin input-line 256 stdin read-line throw while
    0 n-forms !
    ." WORD" 9 emit input-line over type cr
    input-line swap input-word s-to-cs
    input-word parse-khak
    ." END-WORD" 9 emit n-forms @ 0 .r cr
  repeat drop ;

parse-input
bye
"""

def analyze_words(
    words: list[str], repo: str | Path = DEFAULT_REPO, *, timeout: float = 60
) -> list[dict]:
    """Передать словоформы как есть и вернуть все разборы в порядке выдачи."""
    for word in words:
        if not word or "\n" in word or "\r" in word or len(word.encode("utf-8")) > 255:
            raise ValueError(f"Недопустимая словоформа: {word!r}")
    if not words:
        return []

    repo = Path(repo).expanduser().resolve()
    if not (repo / "khakas" / "dict.fs").is_file() or not (repo / "parser.fs").is_file():
        raise ValueError(f"По этому пути нет исходников анализатора: {repo}")

    # Старый master использует системный Gforth и строковые буферы.
    gforth = DEFAULT_REPO / "scripts/run_gforth.sh" if (repo / "dstack.fs").is_file() else "gforth"
    process = subprocess.run(
        [gforth, "-m32M", "-e", FORTH],
        cwd=repo,
        env={**os.environ, "LC_ALL": "C.UTF-8"},
        input="\n".join(words) + "\n",
        capture_output=True,
        encoding="utf-8",
        timeout=timeout,
    )
    if process.returncode:
        detail = process.stderr.strip() or process.stdout.strip()
        raise RuntimeError(f"Gforth завершился с кодом {process.returncode}\n{detail}")

    results = []
    analyses = None
    for line in process.stdout.removesuffix("\n").split("\n"):
        if not results and analyses is None and line.startswith("parsing dictionary: "):
            continue
        marker, separator, fields = line.partition("\t")
        if marker == "WORD" and analyses is None and separator:
            word = fields
            analyses = []
        elif marker == "ANALYSIS" and analyses is not None:
            analyses.append(_parse_analysis(fields))
        elif marker == "END-WORD" and analyses is not None and fields == str(len(analyses)):
            results.append({"word": word, "analyses": analyses})
            analyses = None
        else:
            raise RuntimeError(f"Неожиданная строка в выводе анализатора: {line!r}")

    if analyses is not None or [result["word"] for result in results] != words:
        raise RuntimeError("Suddenly вернул неполный или неожиданный вывод.")
    return results


def _parse_analysis(fields: str) -> dict:
    try:
        # Значение из словаря идёт последним и может содержать табуляцию.
        (
            lemma, stem, pos, entry_id, tags, affixes, form_flags,
            morphonemes, reduplication, prefix,
            headword_number, dictionary_flags, dictionary_stems, gloss,
        ) = fields.split("\t", 13)
        return {
            "lemma": lemma,
            "stem": stem,
            "pos": pos,
            "entry_id": int(entry_id),
            "tags": tags,
            "affixes": affixes,
            "form_flags": form_flags,
            "morphonemes": morphonemes or None,
            "reduplication": {"tag": reduplication, "prefix": prefix} if reduplication else None,
            "headword_number": int(headword_number),
            "dictionary_flags": int(dictionary_flags),
            "dictionary_stems": dictionary_stems.split(),
            "gloss": gloss,
        }
    except ValueError as error:
        raise RuntimeError(f"Не удалось прочитать разбор: {fields!r}") from error


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=DEFAULT_REPO, help="путь к исходникам анализатора")
    parser.add_argument("words", nargs="+", help="словоформы для разбора")
    args = parser.parse_args()
    try:
        results = analyze_words(args.words, args.repo)
    except FileNotFoundError:
        parser.exit(1, "Команда gforth не найдена. Установи пакет gforth.\n")
    except (ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
