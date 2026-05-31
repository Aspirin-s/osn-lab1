# v2_manual_review_sheet.csv 填写规范

复核 `v2_manual_review_sheet.csv` 的 80 条记录时，可以把任务理解成：每条记录都要判断“它是否真的相关、主要讲什么、表达什么情绪、是否能支持因果说法、里面的引用能不能放心用”。

## human_relevance

填三选一：

- `yes`：明确讨论 AI companion，并且和安全过滤、更新、记忆、亲密关系变化、迁移等主题有关。
- `partial`：和 AI companion 有关，但主题比较弱、语境不完整，或者只是间接相关。
- `no`：不是 AI companion，或只是普通 AI/聊天机器人/平台讨论，不能用于本实验分析。

范例：

```text
yes
partial
no
```

## human_primary_theme

只能选一个最主要主题：

```text
filtering_and_censorship
update_related_grief
loss_of_intimacy_or_personality
memory_and_continuity
migration_or_platform_switching
workaround_discussion
neutral_or_supportive_safety
not_relevant
```

大致判断方式：

- 主要抱怨过滤、NSFW 限制、审查、拒答：`filtering_and_censorship`
- 主要说更新后 bot 变了、关系受损、感到失落：`update_related_grief`
- 主要说伴侣变冷、人格消失、亲密感下降：`loss_of_intimacy_or_personality`
- 主要说忘记过去、记忆丢失、上下文断裂：`memory_and_continuity`
- 主要说换平台、找替代品、备份角色设定：`migration_or_platform_switching`
- 主要分享绕过过滤、提示词技巧、解决办法：`workaround_discussion`
- 主要支持安全机制，或表达中性看法：`neutral_or_supportive_safety`
- 如果 `human_relevance=no`，这里填：`not_relevant`

## human_emotion

填最明显的情绪，可以用一个词：

```text
frustration
sadness
grief
betrayal
anger
concern
confusion
hope
neutral
unclear
```

范例：

- “Why did they ruin my companion?” -> `frustration`
- “I miss how she used to be.” -> `grief` 或 `sadness`
- “I understand why filters exist.” -> `neutral`
- 只是技术讨论、没有明显情绪 -> `unclear`

## human_causal_link

判断文本能不能支持“某个机制导致某种后果”：

```text
explicit_causal
temporal_association
co_occurrence_only
unclear
```

含义：

- `explicit_causal`：作者明确说“因为更新/过滤/记忆变化，所以伴侣变了/我很难过”。
- `temporal_association`：作者说“更新之后变了”，但没有强因果论证。
- `co_occurrence_only`：同一条里同时提到过滤和情绪，但没有说明两者关系。
- `unclear`：看不出来。

这个列很重要，因为新版论文要避免把“共现”写成“因果”。

## human_quote_ok

判断这条记录里的文字能不能作为论文引用素材：

```text
yes
no
context_needed
```

- `yes`：表达清楚、上下文足够、没有明显误读风险。
- `no`：不适合引用，比如太隐私、太混乱、攻击性强、上下文容易误导。
- `context_needed`：摘要不够，需要点开原帖或看全文再决定。

## 建议填写顺序

1. 先看 `title` 和 `excerpt_900`。
2. 判断 `human_relevance`。
3. 如果是 `no`，主题填 `not_relevant`，其他列可以填 `unclear` 或留简短备注。
4. 如果是 `yes/partial`，再填主题、情绪、因果强度和引用可用性。

可以先复核 10 条让我检查一下你填得是否一致，再继续剩下 70 条。
