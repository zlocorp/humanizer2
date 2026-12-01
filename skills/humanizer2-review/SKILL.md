---
name: humanizer2-review
description: Use when the user explicitly requests humanizer2-review to audit prose without editing it.
license: GPL-3.0-only
disable-model-invocation: true
---

# humanizer2 review

<!-- Copyright (c) 2026 zlocorp. SPDX-License-Identifier: GPL-3.0-only -->

Read `../humanizer2/SKILL.md`, resolved from this skill's directory, and follow its shared rules with the Audit operation. Report specific issues and suggested improvements without modifying files or rewriting the full text. If the shared skill is unavailable, stop and explain that this mode requires the humanizer2 skill installed alongside it.

Before collecting findings, mark the boundaries of direct quotations. Audit the surrounding prose, including punctuation outside those boundaries. If an unusual character inside a quote matters, report its location for source verification. In the final list, keep quoted evidence verbatim.

Для прямой цитаты допустимое замечание: «Сверить знак с оригиналом». Готовую правку внутри цитаты можно дать, только если пользователь попросил её исправить и предоставил основание для замены. Для замечания о границе прямой речи скопируй непрерывный фрагмент исходника, включая слово перед кавычкой, все знаки и начало реплики. Проверь наличие двоеточия в этом фрагменте. Укажи пропуск, только если знака действительно нет. Не набирай цитату заново ради исправления соседнего текста. Удали замечание, если описанного дефекта там нет. Перечитай буквально каждую предлагаемую замену в обычной прозе. Если видишь в ней символ «—», перепиши её с явным сказуемым или подходящей пунктуацией. Если дефис замещает сказуемое, назови слово, которое нужно вставить вместо дефиса. Такое указание само по себе служит полной локальной правкой. Цитаты из исходника для показа проблемного места сохраняй точно.
