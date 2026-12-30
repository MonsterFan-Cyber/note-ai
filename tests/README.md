# 测试目录

```text
tests/
├── unit/                 自动化回归测试
├── cases/                手动验收用例与绘图输入
├── resources/            本机输入材料，按 models/papers/src/archive 分类
└── workspace/            手动验收或演示输出
```

## 自动化测试

测试按被测能力组织在 `unit/`。从仓库根目录运行：

```powershell
python -B -m unittest discover -s tests/unit -v
```

单独运行绘图测试：

```powershell
python -B -m unittest discover -s tests/unit -p test_draw.py -v
```

`unit/__init__.py` 使仓库级 unittest discovery 也能递归发现这些测试。

## 手动用例

`cases/acceptance.md` 记录面向技能路由、确认、写入边界和实际渲染的人工验收场景。`cases/draw/` 保存可供绘图功能测试的输入与样例脚本，不属于自动化测试模块。

## 本机资源与工作区

`resources/` 和 `workspace/` 由 `.gitignore` 忽略。前者仅放本机验证所需的外部模型、论文、源码快照和历史归档。后者仅放人工验收过程中的临时笔记、图片、缓存和其他输出。二者没有固定内容时可保持为空。

可复现的自动化测试优先用测试代码创建小型临时输入。大型外部资源由使用者按具体测试需要准备，不作为完整测试套件的默认前置条件。添加团队共享且轻量的 fixture 时，应放在受版本控制的 `unit/fixtures/`，并注明来源和许可。
