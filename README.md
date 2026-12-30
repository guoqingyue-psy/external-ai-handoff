# 遗留脑电数据再分析 · 双端交接

[**打开最新交接**](HANDOFF.md)　·　[实验设计与原文参数](START_HERE.md)　·　[分析路线](LEARNING_GOALS.md)　·　[本地核查表](docs/LOCAL_CHECK.md)

工作分支为 [`legacy-erp`](https://github.com/guoqingyue-psy/external-ai-handoff/tree/legacy-erp)。`main` 继续原项目。本分支公开，协作双方只同步可以公开的说明、代码和进度摘要。实际数据、私人笔记和结果保存在获准的研究环境内。

## 换一端时，复制这一句

> 接手遗留脑电项目。打开 https://github.com/guoqingyue-psy/external-ai-handoff/tree/legacy-erp ，只用 legacy-erp 最新提交，按 AGENTS.md 读取 HANDOFF.md 和背景。先报交接号、提交短码和唯一下一步，再接着做。无法读取时明确说明。别把真实数据、路径或未公开结果发到外部。

## 做完时，复制这一句

> 同步遗留脑电。按 AI_WORKFLOW.md 更新 HANDOFF.md，检查本轮可公开的改动，只提交到 legacy-erp。回读远端后给我交接号、提交链接和下一步。没有写权限就给我一段能转交的脱敏交接，注明未同步。

有读取权限就能接手，有写权限才能发布。无需两端使用同一个账号。若只能复制文字，见 [备用交接方式](COPY_PROMPT.md)。

## 这批分析分两条线

| 线索 | 先看什么 | 哪些材料决定能否继续 |
| --- | --- | --- |
| A · 默念任务 | P300 的探测项与陪衬项之差有没有缩小，等待选项时各题型怎样变化 | 分组、题型、题目与选项时标、可用的个人波形 |
| B · 反馈任务 | 过去收到的反馈与当前题作答前的 CNV 有什么关系 | 真实给分顺序、行为与脑电逐试次对应关系 |

[协作约定](AGENTS.md) 说明怎样开始工作。[同步流程](AI_WORKFLOW.md) 包含 GitHub 连接、命令行和冲突处理。每轮只维护一份 [HANDOFF.md](HANDOFF.md)，旧版本由 Git 保存。
