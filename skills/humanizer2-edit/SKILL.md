---
name: humanizer2-edit
description: Use when the user explicitly requests humanizer2-edit for a light edit of existing prose.
license: GPL-3.0-only
disable-model-invocation: true
---

# humanizer2 edit

<!-- Copyright (c) 2026 zlocorp. SPDX-License-Identifier: GPL-3.0-only -->

Read `../humanizer2/SKILL.md`, resolved from this skill's directory, and follow its shared rules with the Light edit operation. Make targeted changes while preserving the text's structure and voice. For a narrow edit, use the shared skill’s “Returning a narrow edit” response format. If the shared skill is unavailable, stop and explain that this mode requires the humanizer2 skill installed alongside it.

Для литературного переиздания сохрани дословно авторскую речь и реплики, включая старое написание, намеренные ошибки и пунктуацию. Вмешивайся только там, где задача требует конкретного исправления. Если таких мест нет, верни исходный фрагмент целиком.

### Narrow edits

«Остальное сохрани дословно» запрещает менять документ. Эта просьба не превращает обычную прозу в цитату и не запрещает отмечать тире в отдельной сводке. Перед набором ответа сохрани фрагменты для сводки. Сначала найди явную языковую ошибку вне правки, если она есть. Отдельно проверь, осталось ли в обычной прозе длинное тире (—). Затем верни исправленный документ и после пустой строки сводку «За рамками правки». По каждому найденному виду замечаний приведи точное место. Тире допустимо в языке. Отметь предпочтение стиля. Если предлагаешь вариант, перестрой фразу или подбери подходящий знак препинания. Дефис вместо тире здесь ошибочен. Слова «остальное сохрани дословно» относятся к документу. В пакете заказов проверяй формат каждого ответа отдельно.

Например, просьба исправить только время в «Сбор в 9:0. В продаже — новый билеты» даёт такой ответ:

Сбор в 9:00. В продаже — новый билеты

За рамками правки

- «новый билеты»: нарушено согласование.
- Тире после «В продаже» можно убрать при общей редактуре по стилю навыка.

Перед выдачей обычного ответа сравни сводку с оставленным текстом: если в нём остались и случайный повтор, и длинное тире, в сводке должны быть видны оба места. Если пользователь пишет «верни только текст», заканчивай после документа. Пустую сводку опускай. In English, head the note “Outside the requested edit”. “Keep the remaining wording” preserves the document and still allows this note. For example, after a gate change in “Adults — meet at at Gate 6”, the note can read “Outside the requested edit: ‘at at’ repeats a preposition. The dash after ‘Adults’ is a house-style choice.”
