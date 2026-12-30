# 例：FlashAttention 前向块级调度

> 这是 note-draw 产出的一篇成品笔记样例：一张严格对齐的工程主图、一张存储图，配编号一致的独立伪代码。读者对照图片就能还原执行过程，不必打开源码。图片为压缩缩略图，原图由文末命令现场生成。

## 范围与假设

单头、方形、非因果前向，无 dropout。$Q/K/V/O$ 形状为 $N\times d$，$LSE$ 为 $N$。$N=256$，$d=128$，$B_r=B_c=64$，$B_k=B_v=32$。图中容量按 FP32（4 字节）估算，CPU 校核使用 float64、不模拟 FP32 舍入。依据 [FlashAttention-2 算法 1](https://arxiv.org/pdf/2307.08691)，块内 k 归约与 w 输出列循环为教学展开，单缓冲分配是本例选择，不代表所有实现。

## 矩阵对齐与循环编号

![FlashAttention 工程主图](featured-eng-overview.jpg)

*图 1：$Q/S/O$ 共享 query 行轴，$K^\top/S$ 共享 key 列轴，$V/O$ 共享输出列轴；同一编号表示同一循环。`i` 为并行 CTA 分工，`k` 完成后先更新在线状态、再执行同层 `w`。$S/E$ 的 $N\times N$ 外框只表示逻辑范围，仅当前 $B_r\times B_c$ 块在片上存在。*

| 编号 | 变量 | 范围与步长 | 执行关系 |
|---|---|---|---|
| 1 | `i` | $[0,256)$，$+64$ | 并行 CTA |
| 1.1 | `j` | $[0,256)$，$+64$ | 串行扫描 KV |
| 1.1.1 | `k` | $[0,128)$，$+32$ | QK 归约 |
| 1.1.2 | `w` | $[0,128)$，$+32$ | 更新 U 列块 |

## 存储与同步

![FlashAttention 存储图](flash-attention-storage.jpg)

*图 2：$Q$ 跨 `j` 驻留，$K$ 每 `k` 替换、$V$ 每 `w` 替换、$E$ 每 `j` 替换；共享内存合计 64 KiB/CTA（教学分配，未计 padding 与 scratch）。*

## 执行骨架（独立 `pseudocode.md` 摘要）

```text
[1] parallel_for i in range(0, N, Br):
    I = [i, min(i+Br,N));  load Q[I,:]
    m=-inf[|I|]; ell=0[|I|]; U=0[|I|,d]
    [1.1] for j in range(0, N, Bc):
        J=[j,min(j+Bc,N)); S=0[|I|,|J|]
        [1.1.1] for k in range(0,d,Bk):
            S += Q_smem[:,R] @ transpose(K_smem[J,R])
        [A] m' = max(m, rowmax(S)); alpha = exp(m-m'); E = exp(S-m')
            ell = alpha*ell + rowsum(E)
        [1.1.2] for w in range(0,d,Bv):
            U[:,W] = alpha[:,None]*U[:,W] + E_smem[:,J] @ V_smem[J,W]
        m = m'
    [F] O[I,:] = U/ell[:,None];  LSE[I] = m+log(ell)
```

## 这张图为什么有用

- 隐藏源码，沿编号即可推回每次访问的区间、依赖与写回条件。
- 普通块与尾块都能追踪：越界读填 0、尾列不写回、协作同步不提前退出。
- 主图只保留循环标签与更新公式，完整执行骨架放进独立文档，图片不被代码淹没。

> 复现命令：`python -B -X utf8 skills/note-draw/examples/engineering/flash_attention.py --out <目录>`，会生成 `overview`/`storage` 图、`pseudocode.md` 与数值校核报告。