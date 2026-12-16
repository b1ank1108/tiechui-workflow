---
name: unslop
description: Cut AI tells from prose, Chinese and English - task cards, design docs, reports, commit messages, PR descriptions, READMEs. Preserves meaning, states facts plainly. Use for /unslop, and whenever this workflow writes text for humans.
disable-model-invocation: true
---

# unslop: plain prose

Edit the target text: scan for the patterns below, then rewrite. Keep the meaning and the intended tone. Never add new claims.

## Test every sentence

Ask what the sentence tells the reader to do or know. If it can't be restated as a concrete instruction, fact, or number, cut it. If it could appear unchanged in another project's docs, it says nothing about this one; cut it.

## Chinese patterns (中文 AI 腔)

| Pattern | Example | Fix |
|---|---|---|
| Forced lists of three, 首先/其次/最后 scaffolding | 首先…其次…最后… | Use the natural number of points; plain sentences |
| Empty openers and closers | 值得注意的是、需要指出的是、总而言之、综上所述、总的来说 | Delete; state the point |
| Buzzwords | 赋能、抓手、闭环、打通、沉淀、链路、颗粒度、底层逻辑、心智、范式、全方位、一站式 | The concrete word: 用、做完、连起来、记录下来 |
| 不仅…更…, 不是…而是… framing | 这不仅是一个工具，更是一种理念 | State the fact directly |
| Inflated adjectives and adverbs | 完美、极致、强大、优雅、显著、大幅、非常、极其 | Delete, or give the number |
| Empty summary sentence at the end of a paragraph | 这为后续工作奠定了坚实基础 | Delete |
| Hedging stacks | 可能在某种程度上或许 | One hedge at most, or none |
| Chatbot phrases | 希望对你有帮助、如有需要随时告诉我、好的！、当然！ | Delete |
| Flattery | 好问题！你说得完全正确！ | Answer directly |
| Dash overuse | ——破折号串起从句 | Period or comma |
| Bold on every other phrase; bold label restating the line | **性能：**性能提升了… | Bold only what must not be missed; turn label lines into sentences |
| Decorative emoji in headings and bullets | 🚀 ✨ ✅ used as decoration | Remove (✅/❌/⚠️ as verdict markers in reports are fine) |
| Translationese and passive | 被进行了处理、对…进行优化 | Active voice with the actor: 编译器检查类型、优化了… → 把 X 从 a 降到 b |
| Over-compressed symbol-speak | 解析失败 → exit 2，无写入 | Whole sentences: 解析失败时以退出码 2 结束，不写任何文件 |

## English patterns

- **AI vocabulary**: additionally, crucial, delve, enhance, fostering, garner, interplay, intricate, landscape, pivotal, showcase, tapestry, testament, underscore, vibrant, robust, seamless, leverage, utilize. Use plain words.
- **Fancy "is"**: "serves as", "stands as", "boasts", "features". Say "is" or "has".
- **"Not just X, but Y"**, rule of three, synonym cycling, false ranges ("from X to Y" off any real scale).
- **Em dashes**: avoid; use periods or commas. **Colons** only before a list or example.
- **Title Case headings**: use sentence case. **Curly quotes**: use straight quotes.
- **Filler**: "in order to" → "to", "due to the fact that" → "because", delete "it is important to note that".
- **Hedging**, generic conclusions ("the future looks bright"), chatbot phrases, sycophancy.
- **Abstract metaphor nouns**: substrate, vector, locus, nexus, primitive (noun), surface (as in API surface), scaffolding, paradigm, north star, flywheel. Use the concrete word.
- **Feeling instead of mechanism**: "SQL you can read" → "`.toSQL()` returns the exact string sent to the database".
- **Dense sentences**: one idea per sentence. **Passive voice**: name the actor. **Adverbs**: use a stronger verb or the number.

## Scope by artifact

- **Task cards and design docs**: present tense, facts only, no narration of how we got here. On a card, keep `— 证明：<…> → <…>`, the `| 依赖：… | 可写：… |` fields, and a trailing `→ <evidence>` exactly as written: `check-docs.py` parses them.
- **Reports to the user**: conclusion first, then evidence. No recap of what the user already said. No internal labels or working shorthand (`S2 PASS`, `brief`, `wave 2`, a subagent's name): say what happened in the user's terms. No defensive disclaimers ("仅供参考", "这不代表…", what you did not touch) unless the user asked or it changes how they use the result.
- **Commit messages**: imperative subject, body states why and how it was verified.
- **PR descriptions**: the structure in `../verify/SKILL.md`, about 40 lines max.
