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

При точечной правке «остальное сохрани дословно» относится к самому документу. Если за границей правки остались явная ошибка и длинное тире в обычной прозе, после документа укажи место ошибки и отдельно место тире. Сохрани слова автора, когда достаточно одного знака.

Для запроса «Исправь только запись времени. Остальное сохрани дословно» и исходника `Сбор в 9:0. Вход — по по списку.` ответ выглядит так.

Сбор в 9:00. Вход — по по списку.

За рамками правки

- В «по по» повторился предлог.
- Тире после «Вход» допустимо. При общей редактуре его можно убрать по правилам стиля.

Если пользователь пишет «верни только текст», заканчивай после документа. Пустую сводку опускай. In English, head the note “Outside the requested edit”. “Keep the remaining wording” preserves the document and still allows this note. For example, after a gate change in “Adults — meet at at Gate 6”, the note can read “Outside the requested edit: ‘at at’ repeats a preposition. The dash after ‘Adults’ is a house-style choice.”
