# FlashAttention 工程案例

本例依据 FlashAttention-2 前向在线状态更新，绘制块级教学调度。默认单头、非因果、无 dropout，N=256、d=128、Br=Bc=64、Bk=Bv=32。Q 行块并行，块内按 KV 块串行。k 归约和 w 输出列循环用于展开块内关系，不代表实际库的指令调度。

运行时输出 overview 与 storage 的 SVG/PNG、独立 `pseudocode.md`、`verification.json`、项目内重绘入口和预览校样：

```powershell
python -B -X utf8 <技能目录>/examples/engineering/flash_attention.py --out <项目目录>/figures/flash-attention
```

`Config` 支持正整数维度和分块做 CPU 数值核对。绘图高亮与排版针对默认配置，更换配置后需调整布局并重新目检。示例用 FP32 容量模型，选择同步单缓冲和独立 Q/K/V/E 共享区，合计 64 KiB/CTA，不含 padding 与归约 scratch。CPU 校核为 float64，不模拟 GPU 舍入和同步。寄存器逻辑状态容量不能推断编译后寄存器占用或硬件可运行性。

固定种子校核默认块和 N=11、d=7 的非整除尾块。`--force` 才覆盖已有输出。用户提供真实内核、掩码或其他算法版本时，以其材料重画。

算法依据为 [FlashAttention-2 Algorithm 1](https://arxiv.org/pdf/2307.08691)。参考 [算法 1、2 和图 2、3](https://arxiv.org/pdf/2307.08691) 核对前后向分工、在线归一化、掩码和反向 dQ 合并。GEMM 分层与流水线可参考 [CUTLASS](https://docs.nvidia.com/cutlass/latest/media/docs/cpp/efficient_gemm.html)。
