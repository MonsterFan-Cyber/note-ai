# 仓库维护

- 每批对 `skills/note/` 分发内容的修改都要递增 `skills/note/SKILL.md` 的 `metadata.version`、同步根目录 `README.md` 的当前版本，并在对应主版本的变更记录文件中新增同版本小节。开始修改前查阅 [版本维护清单](changelog/README.md)。
- 交付前运行 `python -B -X utf8 scripts/check_note_release.py`。若变更影响笔记模板的输出契约，按维护清单同时更新对应模板版本和校验用例。
