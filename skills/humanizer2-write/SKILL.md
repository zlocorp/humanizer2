---
name: humanizer2-write
description: Use when the user explicitly requests humanizer2-write to create new prose.
license: GPL-3.0-only
disable-model-invocation: true
---

# humanizer2 write

<!-- Copyright (c) 2026 zlocorp. SPDX-License-Identifier: GPL-3.0-only -->

Read `../humanizer2/SKILL.md`, resolved from this skill's directory, and follow its shared rules with the Write operation. If the shared skill is unavailable, stop and explain that this mode requires the humanizer2 skill installed alongside it.

For a hard word or character limit, verify the exact text before delivery. При запросе «не больше N слов» вызови доступный локальный счётчик на окончательном варианте. Если число больше N, сократи текст и измерь снова. Отдай ту формулировку, которую проверил. Если инструмент недоступен, выбери более короткую формулировку с запасом в несколько слов. Preserve the source’s qualifiers about pace, scope and completion.
