# 工具手册

以下脚本用于只读检查源码与模型、导出图、校验笔记，确认大纲前不运行目标项目代码。从本技能根目录解析 `scripts/`，使用目标环境 Python 3.11+，建议 `python -B -X utf8` 避免写入技能缓存。命令中的路径一律换成绝对路径，含空格加引号。可选依赖见 `scripts/requirements-model.txt`，校验用 PyYAML。缺包先降级，不自动下载模型或升级环境。

## 源码与模型检查

`python -B -X utf8 <技能根>/scripts/inspect_model.py <path> [选项]`

`<path>` 为 Python 源码、模型目录、单个权重文件或已导出的 `.pt2`。

| 输入与选项 | 作用 | 输出 |
| --- | --- | --- |
| 模型目录 `--config --json` | 读取本地 config.json、Safetensors 头与索引 | JSON |
| `<源码.py> --tree [--mermaid] [--module Attention]` | 静态提取类、构造赋值与调用位置 | `--mermaid` 输出 Mermaid，否则 JSON |
| `<源码.py> --entry Attention.forward` | 将函数或方法的语句、条件、循环和返回绘为静态控制流图 | Mermaid；默认标准输出，`--json` 加证据元数据，`--out` 写入新目录的 flow.mmd |
| 模型目录 `--tree --mermaid --json --out <新目录>` | 用已安装 Transformers 内置实现和 meta 构造模块树 | tree.mmd 与 structure.json |
| `--weights [--shapes --inputs inputs.json] [--fx]` | 加载本地 Safetensors，记录实际模块边界 | 运行观测写入 JSON |
| `<模型.pt2> --netron` | 查看已导出图 | 启动本地服务 |

填表要点：

- 源码模式只解析源码。语法错误可加 `--allow-partial` 恢复可解析前缀；图会标明部分源码，标准错误报告解析范围与原错误，JSON 记录 `omitted_source`。入口不在可解析前缀内或无法恢复任何语句时报错。缺失依赖不影响语法解析，被调函数在控制流图中保留为调用节点。工具诊断中的源码行号仅供定位。
- `--tree` 保留至少有一个调用赋值候选的属性。`assignments:` 表示同一属性的多个候选，`?` 表示该候选未识别为直接调用，完整赋值记录与 `unresolved` 诊断在 JSON。工厂、普通函数返回值和动态属性是否为子模块仍需回查。
- `--entry` 默认上限 250 个节点，`--max-nodes` 调整。
- 模块树可加 `--module model.layers.0` 或 `--expand 0` 展开重复层。`W` 为权重形状，`--with-params` 显示本节点直接参数量。无配置、未知架构或资源不足则退回元数据与源码。只需纯 JSON 时去掉 `--mermaid`。使用新目录避免覆盖。
- 仅在可信模型且资源足够时用 `--weights`；`--shapes` 记录实际模块边界，`--fx` 尝试追踪。示例输入 `{"x":{"shape":[1,4,576],"dtype":"float","fill":0.25}}` 适用于签名 x、宽 576 的 MLP；键必须匹配参数名，dtype 支持 float（跟随参数）、int64、bool。只支持这些张量关键字参数，复杂 mask、缓存等必须单独核对，不伪造运行记录。
- 导出与查看仅在用户要求时进行：`--export --out <新缓存目录>` 生成 graph.pt2，并对照同一输入的输出。

## TensorFlow 转 Mermaid

`python -B -X utf8 <技能根>/scripts/tensorflow_to_mermaid.py <path> [选项]`

默认向标准输出写 Mermaid，`--out <新文件.mmd>` 保存。脚本按图表规则的默认色板，根据算子或可识别的源码调用给数据、层运算、归一化、普通运算与注意力节点绑定颜色；配色用于阅读，权重能否训练仍须核对源码及配置。

| 输入与选项 | 输出范围 |
| --- | --- |
| `<源码.py> --entry Transformer.body` | 与 inspect_model.py `--entry` 共用静态分析，含直接赋值或返回处的 tf.cond 谓词、回调和合流，也支持 `--allow-partial`。异常处理和模式匹配标为未展开；张量形状、跨函数数据依赖和动态状态需另行核实。 |
| `<graph.pb> --target encoder/output:0` | 读取 .pb/.pbtxt 的 GraphDef，也支持 .meta 的 MetaGraphDef；保留节点、操作类型、已记录形状、数据端口与虚线控制依赖。功能式条件节点显示已记录的分支函数名，被封装的函数体保留在调用节点处。 |

图文件模式需 `python -m pip install tensorboard` 提供 protobuf 定义。可重复传 `--target` 选取一个或多个节点及其上游依赖。两种模式默认最多输出 250 个节点，超过时调整范围或设 `--max-nodes`。输出前回查源码或导出配置，在笔记中保留证据范围，并按图表规则检查实际渲染。

## 交互查看

仅用户要求时运行。已有可信 graph.pt2 用 `--netron` 直接查看；单个 .safetensors 用 `--netron` 只保证尝试查看权重。导出示例：`model-dir --weights --module model.layers.0.mlp --inputs inputs.json --export --out <新缓存目录>`，生成 graph.pt2 并对照同一输入的输出；把 `--export` 换成 `--netron` 可在导出后启动本地服务。用独立终端运行，提供回环地址，Ctrl+C 停止，不要上传。服务启动不代表图形已核验。失败则报告具体阶段、未覆盖路径与可用的静态替代结果，不使用未验证的导出文件。

## 校验

单篇：

`python -B -X utf8 <技能根>/scripts/validate_note.py <笔记> --template <技能根>/outlines/ai-src.md`

按实际模板传入 Markdown 路径；论文正文也参与分析的源码模块笔记加 `--with-paper-background`，自定义大纲用 `--outline <已确认的 Markdown 大纲>`，总览用 `outlines/repo-overview.md`。含公式加 `--math`：脚本从正文和表格提取同行行内公式与跨行独立公式，跳过围栏代码和行内代码，用本地 Node.js 可加载的 KaTeX 校验；KaTeX 可从调用目录的 node_modules 或 NODE_PATH 加载，缺依赖时明确报告公式检查不可用，按[交付检查](../rules/validation.md)降级。KaTeX 通过后仍需在目标预览中检查公式与表格的组合显示。模板版本、动态标题与旧版兼容规则见[交付检查](../rules/validation.md#模板版本与动态标题)。

成组：

`python -B -X utf8 <技能根>/scripts/validate_notebook.py <总览文件>`

在逐篇校验后执行，检查总览索引、组内链接和本地 `source.path`。本地 `source.path` 按每篇文件所在目录解析，允许绝对路径；网络来源使用 `url` 或 `doi`，有效性与内容由人工核实。第 3 版总览检查专用笔记目录里的 Markdown，支持从顶层总览直接链接任何一篇，或通过 repo-overview 子系统总览导航。

两个脚本只读。退出码 0 通过、1 内容错误、2 输入或依赖错误。候选稿应保留最终的相对路径关系。
