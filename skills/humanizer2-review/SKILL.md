---
name: humanizer2-review
description: Use when the user explicitly requests humanizer2-review to audit prose without editing it.
license: GPL-3.0-only
disable-model-invocation: true
---

# humanizer2 review

<!-- Copyright (c) 2026 zlocorp. SPDX-License-Identifier: GPL-3.0-only -->

Read `../humanizer2/SKILL.md`, resolved from this skill's directory, and follow its shared rules with the Audit operation. Report specific issues and suggested improvements without modifying files or rewriting the full text. If the shared skill is unavailable, stop and explain that this mode requires the humanizer2 skill installed alongside it.

Check direct speech as two spans. Keep the quotation verbatim. Check the reporting clause and punctuation before the opening quote as ordinary prose.

Для каждого подтверждённого замечания укажи короткий дословный фрагмент в обратных кавычках и одно конкретное действие. Проверь, что исходный текст можно найти по твоей выдержке вместе с самой ошибкой. Если точно такая же строка встречается ещё раз, укажи раздел или соседние слова, по которым читатель найдёт нужное вхождение. Если слова повторяются в дословной цитате и в авторской подписи, статус каждого вхождения определяется его местом. Сохрани цитату и проверь подпись отдельно. Для замечания о прямой речи включи последнее слово автора, все знаки и первое слово реплики. В сочетании `ответил: «Да` двоеточие уже стоит. Пропусти это место в списке замечаний. Для `ответил «Да` предложи поставить двоеточие после «ответил». Для отдельного слова в составе предложения, например `термин «спрос»`, двоеточие не требуется.

Если в параллельной конструкции дефис стоит на месте пропущенного глагола, предложи вернуть глагол из первой части в нужной форме. Во фрагменте `сестра - пальто` вставь «выбрала» вместо дефиса, если в первой части речь шла о выборе одежды. Совет «заменить дефис тире» нарушает стиль навыка. В обычной прозе предложи формулировку без длинного тире. Для сомнительного знака внутри прямой цитаты предложи сверку с оригиналом. Исправление внутри цитаты требует просьбы пользователя и основания для замены.
