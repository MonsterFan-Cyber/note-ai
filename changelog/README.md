# 版本修改记录

`changelog/<技能名>/<主版本>.x.md` 按技能与主版本记录变更。同一主版本的各版本使用二级标题，从新到旧排列。`note` 目前处于 0.x 开发阶段，历史记录从 0.0.0 开始。早期设计文档中的 `v5` 是该文档的修订号。

## note 版本更新清单

| 位置 | 何时更新 | 更新内容 |
| --- | --- | --- |
| [`skills/note/SKILL.md`](../skills/note/SKILL.md) | 每批修改 `skills/note/` 的分发内容 | 递增 `metadata.version`。兼容修正升补丁位，兼容新增能力升次版本位，不兼容变更升主版本位。 |
| [根目录 `README.md`](../README.md) | 每次递增技能版本 | 更新「`note` 当前版本为」一行中的版本号，与 `metadata.version` 一致。 |
| `changelog/note/<主版本>.x.md` | 每次递增技能版本 | 在对应主版本文件中新增完整版本的二级标题，写明日期、改动、兼容影响和技能文件 SHA-256。仅主版本变化时新建文件，一级标题如「note 2.x」。 |
| [`skills/note/outlines/`](../skills/note/outlines/) | 新增模板，或改变既有模板的标题、顺序、必填字段等输出契约 | 新模板从 `template_version: 1` 开始。历史上的加速器算子论文与系统论文从第 2 版开始，不补造第 1 版。仅修订提示、配图建议或讲解方式且不改变输出契约时，保持模板版本。既有模板的契约变化时递增该模板自己的 `template_version`，并同步相关校验用例和当前示例。 |
| 使用该模板新建或更新的笔记 | 创作新笔记，或用户批准迁移既有笔记结构 | 按实际采用的模板填写 `template_version`，保留原创建日期。 |

分发内容包括 `skills/note/` 中的入口、工作流、规则、参考资料、模板与脚本。仓库级文档、测试和生成的笔记使用各自的维护流程。技能文件摘要按相对路径顺序计算，忽略 Python 缓存，并将文本文件的 CRLF 归一为 LF。

## 每次交付

1. 修改技能并递增 `metadata.version`，同步根目录 `README.md` 的当前版本。
2. 在对应主版本文件中新增同版本小节。所有技能文件改完后，在仓库根目录执行 `python -B -X utf8 scripts/check_note_release.py --digest`，按 ``- 技能文件 SHA-256 `<摘要>` `` 的格式记录结果。
3. 运行 `python -B -X utf8 scripts/check_note_release.py` 和 `python -B -m unittest discover -s tests/unit -v`。版本检查会比对技能版本、README 版本、最新记录和技能文件摘要。

## 浏览记录

- [note 版本记录](note/)
- [note-draw 版本记录](note-draw/0.x.md)
