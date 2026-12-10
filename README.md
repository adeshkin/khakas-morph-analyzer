suddenly
========
Automatic tests status: [![Build Status](https://travis-ci.org/tuffnatty/suddenly.svg?branch=morphonemic)](https://travis-ci.org/tuffnatty/suddenly)

suddenly is a finite-state morphological analyzer especially effective for agglutinative languages. It employs a domain-specific language to define morphological segmentation rules in pluggable language modules. It is written in Forth language, using GForth as the officially supported implementation.

Currently the following language modules are being tested:

* Khakas
* Old Turkic

## Хакасский разбор из Python

Нужны Python 3.10+ и Gforth (`sudo apt install gforth` на Ubuntu).
Из корня репозитория:

```bash
python3 morph_analyzer.py кізілерге чобадарға
```

Команда выводит JSON со всеми найденными разборами. Из Python можно вызвать
`analyze_words(["кізілерге"])` из модуля `morph_analyzer`.

### Ветки и словари

По умолчанию скрипт использует словарь и правила из текущего рабочего дерева,
включая локальные правки. Посмотреть ветки: `git branch -a`. Чтобы сравнить
разбор с другой веткой, откройте её в отдельном клоне или рабочем дереве
и передайте этот каталог:

```bash
python3 morph_analyzer.py --repo ../analyzer-other-branch кізілерге
```

Для `--repo` нужен совместимый интерфейс Forth-парсера. В
`origin/dict-update-20260313` он отличается; для этой ветки потребуется
адаптация Python-обёртки.
