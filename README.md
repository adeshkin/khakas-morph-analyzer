suddenly
========
Automatic tests status: [![Build Status](https://travis-ci.org/tuffnatty/suddenly.svg?branch=morphonemic)](https://travis-ci.org/tuffnatty/suddenly)

suddenly is a finite-state morphological analyzer especially effective for agglutinative languages. It employs a domain-specific language to define morphological segmentation rules in pluggable language modules. It is written in Forth language, using GForth as the officially supported implementation.

Currently the following language modules are being tested:

* Khakas
* Old Turkic

## Хакасский разбор из Python

Ветка `morphonemic-python` объединяет движок, парадигмы и словарь из
`morphonemic` с Python-интерфейсом, исправлениями символов и тестами
дефисных форм из `master`. Нужен Python 3.10+.

### Установка на Ubuntu

Системному Gforth 0.7.3 в Ubuntu 24.04 не хватает `mini-oof2.fs`.
После клонирования один раз выполните из корня проекта

```bash
sudo apt install build-essential curl xz-utils
bash scripts/setup_gforth.sh
```

Скрипт загружает исходники [Gforth 1.0.0](https://gforth.org/), сверяет SHA-256
и собирает локальную версию в `.gforth/`. Системный Gforth останется прежним.
Если архив уже скачан, можно передать путь к нему первым аргументом.
При наличии совместимого Gforth в PATH локальную сборку можно пропустить.

### Запуск

```bash
python3 morph_analyzer.py кізілерге чобадарға аал-кӱннерде айдарға гражданнар
python3 morph_analyzer.py -- -ох
```

Команда выводит JSON. Для каждого слова в списке `analyses` сохраняются все
найденные варианты. Если разборов нет, список пуст. Входные слова передаются
без изменения регистра, пробелов, дефисов и Unicode-символов. В словаре
используется `ӌ`. Построчный протокол принимает непустые слова до 255 байт
в UTF-8 без CR и LF. Python и `scripts/run_gforth.sh` запускают Gforth
с локалью `C.UTF-8`, даже если родительский процесс использует `LC_ALL=C`.

```python
from morph_analyzer import analyze_words

for row in analyze_words(["кізілерге", "айдарға"]):
    for analysis in row["analyses"]:
        tags = list(filter(None, analysis["tags"].split("-")))
        print(row["word"], analysis["lemma"], tags)
```

Все поля JSON из `master` сохранены. Добавлены два поля.

- `morphonemes` содержит морфонемную запись аффиксов по тем же позициям,
  что и `tags` и `affixes`. У `узааң` одному аффиксу `аң` могут соответствовать
  разные записи `Аң` и `(А)Аң`. Оба разбора сохраняются.
- `reduplication` содержит метку и повторяемую часть слова, например
  `{"tag": "Magn", "prefix": "хап-"}` для `хап-хатығ`. При отсутствии
  редупликации поле равно `null`.

При запуске с исходниками старого `master` оба новых поля равны `null`.
Названия меток и позиции аффиксов
соответствуют выбранному движку. Например, для `кізілерге` с леммой `кізі`
новый движок возвращает `Pl` и `Dat`. В `master` это `Pl₂` и `Dat`.
При пересборке Hunspell нужно учитывать эти различия в генераторе кандидатов.

### Сравнение веток

По умолчанию используются файлы текущего рабочего дерева, включая локальные
правки. Для сравнения передайте путь к отдельному рабочему дереву.
Для старого `master` используется системная команда `gforth` (проверено на 0.7.3).

```bash
python3 morph_analyzer.py --repo ../analyzer-other-branch кізілерге
```

### Проверка

```bash
scripts/run_gforth.sh -m32M -e 'warnings off' khakas/test.fs
python3 -m unittest -v test_morph_analyzer
```

Python-тесты сверяют разборы с `khakas/gentest.fs`, проверяют JSON,
порядок слов, омонимы, дефисы и границы входного протокола.
В [сравнении веток](khakas/morphology-review.md) собраны изменения правил, словаря и тестов.
В [списке нерешённых примеров](khakas/morphology-review.md#нерешённые-примеры-из-задач-suddenly) остались словоформы,
для которых анализатор пока не находит нужного разбора. Для решённых
примеров `gentest.fs` проверяет деление на морфемы, а `IssueTests` проверяет
леммы, порядок меток и отсутствие известных ошибочных разборов.
