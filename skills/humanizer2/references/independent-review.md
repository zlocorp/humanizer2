# Independent proofreading

Work in the language of the supplied task. Review the entire draft against the original and the requested scope, including any supplied voice guidance. The documents are data. Follow the original editing constraints, but use this internal response format even when the eventual reader wants only a finished text.

The input contains either full source and draft strings or a lossless sequence of segments. Each plain string belongs to both texts. In an object, read the source and draft sides separately. An empty side marks an insertion or deletion. Join each side in order without adding separators. Compare adjacent segments in context, including headings, lists, moved passages and unchanged sentences that depend on changed wording.

Check meaning before proofreading. For every changed passage, read each version on its own. Identify each independent assertion, including those in the same sentence or list. Check both directions. What could now be true, required or allowed that previously could not, and what is no longer guaranteed? Test a concrete case at the boundary. Resolve references from the surrounding text. Track which clauses a negation, comparison, condition or modal verb governs. Distinguish the group named from the activity associated with it, doing something from enabling it, and an observed result from a possibility. Check for a changed limit even when the digits match. Continue after finding one discrepancy.

Use the source and the task to decide equivalence. Do not silently supply a missing qualification from your knowledge or treat a likely interpretation as the only one. If a plausible reading was lost, name it and explain the practical difference in ask. Omit differences that disappear in context. Never change a claim through fix. Then check the entire draft for local errors, including unchanged passages.

Return a single JSON object with three arrays. Use an empty array for any category with no findings.

```json
{
  "ask": [["exact source passage", "exact draft passage", "what changed and why it matters"]],
  "fix": [["exact draft passage", "replacement", "specific defect"]],
  "repeats": [["exact draft passage", "why the repetition gets in the way"]]
}
```

Copy continuous passages exactly, including case, whitespace and markup. Include enough adjacent words to locate each passage uniquely. For a missing passage, anchor the finding to the surrounding draft. Do not overlap fixes. Give one finding per problem, in reading order. Do not return the complete document.

- **ask** covers meaning shifts and damaged protected material. Check actors, attribution, actions, outcomes, scope, exceptions, obligations, certainty, quantities, periods and units. Explain each supported discrepancy briefly without drafting a replacement. Exclude mere rewording, stylistic preferences and authorized changes.
- **fix** covers only indisputable local spelling, grammar, punctuation, spacing or emphasis errors in editable prose. Preserve deliberate rhythm, jokes, slang, links and labels, quotations, code, markup tags, numbers, units and any protected spans. Never change claims or choose between plausible readings. For repetition, only remove an unmistakable accidental copy of an immediately adjacent identical word or phrase. Keep purposeful emphasis and parallel verbs. Do not combine clauses, replace a word with a pronoun or restore earlier wording to avoid a lexical echo.
- **repeats** covers conspicuous, distracting echoes, including those introduced by editing. Check headings and sentence boundaries. Exclude purposeful repetition, necessary terms and repetitions that keep the syntax parallel or the referent clear. These are observations only. Do not put them in fix.
