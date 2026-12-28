# 工具手册

从本技能根目录解析 scripts/。使用目标环境的 Python 3.11+，建议 python -B -X utf8，避免写入技能缓存。确认大纲前只读，不运行项目代码。命令中的路径换成绝对路径，含空格加引号。可选依赖见 scripts/requirements-model.txt，校验用 PyYAML。缺包先降级，不自动下载模型或升级环境。

## 结构与数据

以下命令均以 python -B -X utf8 <技能根>/scripts/inspect_model.py 开头。

- model-dir --config --json 读取本地 config.json、Safetensors 头与索引。直接传单个权重文件只读元数据。分片映射不含形状时不猜测。
- `file.py --tree --mermaid --json` 静态提取类、构造赋值与调用位置。可加 `--module Attention` 缩小到一个顶层类。图中保留至少有一个调用赋值候选的属性。`assignments:` 表示同一属性的多个候选，`?` 表示该候选的表达式未识别为直接调用。完整赋值记录及 `unresolved` 诊断保留在 JSON。工厂、普通函数返回值和动态属性是否为子模块仍需回查。
- `file.py --entry Attention.forward` 将指定 Python 函数或方法的语句、条件、循环和返回绘为静态控制流图。默认向标准输出写 Mermaid，可加 `--json` 查看入口与证据元数据，或用 `--out` 写入新目录中的 `flow.mmd`。默认上限 250 个节点，可用 `--max-nodes` 调整。
- 上述两种模式均只解析源码。语法错误时可加 `--allow-partial` 尝试恢复错误之前可解析的前缀。图会标明部分源码，标准错误会报告解析范围和原错误，JSON 会记录 `omitted_source`。若入口不在可解析前缀内，或无法恢复任何语句，命令会报错。引用缺失的依赖不会影响语法解析，被调函数在静态控制流图中保留为调用节点。工具诊断中的源码行号仅供定位。
- model-dir --tree --mermaid --json --out 新目录 使用已安装 Transformers 内置实现和 meta 构造。可用 --module model.layers.0 或 --expand 0 展开重复层。W 为权重形状，--with-params 显示本节点直接参数量。无配置、未知架构或资源不足则退回元数据与源码。
- 输出目录内 tree.mmd 是 Mermaid 源，structure.json 含来源和结构。只需要纯 JSON 标准输出时去掉 --mermaid。使用新目录，避免覆盖。把图块放入已有章节并说明证据类型。
- 仅在可信模型且资源足够时用 --weights 加载本地 Safetensors。增加 --shapes --inputs inputs.json 记录实际模块边界，可加 --fx 尝试追踪。示例输入 {"x":{"shape":[1,4,576],"dtype":"float","fill":0.25}} 适用于签名 x、宽 576 的 MLP。键必须匹配参数名，dtype 支持 float（跟随参数）、int64、bool。只支持这些张量关键字参数；复杂 mask、缓存等必须单独核对，不伪造运行记录。

## TensorFlow 转 Mermaid

`python -B -X utf8 <技能根>/scripts/tensorflow_to_mermaid.py` 支持两种证据来源，默认向标准输出写 Mermaid，可用 `--out <新文件.mmd>` 保存。脚本使用图表规则的默认色板，根据算子或可识别的源码调用给数据、层运算、归一化、普通运算与注意力节点绑定颜色。配色用于阅读，权重能否训练仍须核对源码及配置。

| 输入与参数 | 输出范围 |
| --- | --- |
| `transformer.py --entry Transformer.body` | 与 `inspect_model.py --entry` 共用静态分析，包括直接赋值或返回处的 `tf.cond` 谓词、回调和合流，也支持 `--allow-partial`。异常处理和模式匹配标为未展开。张量形状、跨函数数据依赖和动态状态需另行核实。 |
| `graph.pb --target encoder/output:0` | 读取 `.pb` 或 `.pbtxt` GraphDef，也支持 `.meta` MetaGraphDef。保留节点、操作类型、已记录形状、数据端口与虚线控制依赖。功能式条件节点显示已记录的分支函数名。直接读取导出文件，被封装的函数体保留在调用节点处。 |

图文件模式需要 `python -m pip install tensorboard` 提供 protobuf 定义。可重复传 `--target` 选取一个或多个节点及其上游依赖。两种模式默认最多输出 250 个节点，超过时调整范围或显式设置 `--max-nodes`。输出前回查源码或导出配置，在笔记中保留证据范围，并按图表规则检查 Mermaid 的实际渲染。

## 交互查看

仅用户要求时运行。已有可信 graph.pt2 --netron 直接查看。单个 .safetensors --netron 只保证尝试查看权重。导出示例为 model-dir --weights --module model.layers.0.mlp --inputs inputs.json --export --out 新缓存目录，生成 graph.pt2 并对照同一输入的输出。把 --export 换成 --netron 可在导出后启动本地服务。用独立终端运行，提供回环地址，Ctrl+C 停止。不要上传。服务启动不代表图形已核验。失败则报告具体阶段、未覆盖路径与可用的静态替代结果，不使用未验证的导出文件。

## 图表排查

| 现象 | 排查与降级 |
| --- | --- |
| Mermaid 节点、分支或连线不符合源码 | 回到入口符号和配置，用源码核对节点、边和条件。缩小到有证据的范围，必要时用分支表说明未能绘制的路径。 |
| Mermaid 解析失败 | 先验证只有节点与连线的最小图，再逐步加入带引号的标签、分支条件和 `classDef`。验证实际交付的完整图块。 |
| 解析通过但渲染失败、输出为空或目标页面显示异常 | 检查渲染工具的浏览器依赖、退出状态和实际输出，确认图像非空且可以查看。记录完成了语法解析、人工检查或实际渲染中的哪些步骤。只有实际查看过目标显示效果才能确认该项。 |
| PDF 裁图混入相邻栏或图注 | 回看原页和图注所在区域，结合同栏、跨栏和位图布局调整裁剪边界。工具不可用时引用原图位置并解读。 |
| HTML 图片失去样式或隐藏 | 使用目标渲染器支持的尺寸语法或 Markdown 图片语法，保留替代文本和图注。 |

## 校验

`python -B -X utf8 <技能根>/scripts/validate_note.py <笔记> --template <技能根>/outlines/ai-src.md` 校验单篇 AI 源码笔记。按实际模板传入 Markdown 文件路径。混合材料的模块笔记加 `--with-paper-background`，自定义传 `--outline <已确认的 Markdown 大纲>`。总览使用 `outlines/repo-overview.md`。

含公式时加 `--math`。脚本从 Markdown 正文和表格提取同一行的 `$...$` 与可跨行的 `$$...$$`，跳过围栏代码和行内代码，使用本地 Node.js 可加载的 KaTeX 校验。解析错误包含笔记路径和公式起始行。KaTeX 可从调用目录的 `node_modules` 或 `NODE_PATH` 加载。缺少依赖时命令会明确报告公式检查不可用，按[交付检查](../rules/validation.md)降级。KaTeX 通过后，仍需在可用的目标 Markdown 预览中检查公式与表格的组合显示。

第 2 版起的默认论文模板校验开头的论文信息和链接格式。作者、单位和链接指向的论文版本仍需回查。新笔记使用当前模板版本。AI 源码第 1 至 8 版和 AI 论文第 1 至 4 版的旧大纲已不随技能分发，使用当前模板校验时会得到版本提示。持有原模板时可显式传入其路径，有已确认的自定义结构时用 `--outline`。校验器检查常见源码行号引用，包括链接锚点、文件路径后缀和 YAML 来源字段，其他写法按交付检查回读核对。

默认 AI 源码第 9 版使用七章结构。图与维度表集中在第 2 章，辅助方法及计算子步骤可分别在 3.5、4.3 使用四级标题。第三方网络来源与展开深度按交付检查回查源码。

算法论文第 5 版在第 4 章按实际机制设置至少一个三级标题；算法源码第 4 版在 5.2 设置至少一个四级标题。已有技术集中说明用途与来源，直接调用项补充接口与代价。论文的改动与贡献归属集中在 2.2，源码的基线与改动依据集中在 2.2。源码采用八章结构，示例与验证集中在第 8 章。旧版算法大纲已移除，校验旧笔记时显式传入原模板或已确认的自定义大纲，避免只修改版本字段。

`python -B -X utf8 <技能根>/scripts/validate_notebook.py <总览文件>` 在逐篇校验后执行。第 3 版总览检查专用笔记目录里的 Markdown，支持从顶层总览直接链接到任何一篇，或通过 `repo-overview` 子系统总览导航。第 1 至 2 版总览校验同目录笔记。索引用相对 Markdown 链接，本地 `source.path` 按每篇文件的位置解析。

两个脚本只读。退出码 0 通过、1 内容错误、2 输入或依赖错误。候选稿应保留最终的相对路径关系。
