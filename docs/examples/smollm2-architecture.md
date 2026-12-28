## 模块结构（整体）

```mermaid
graph TD
root["LlamaForCausalLM"]
n1["model<br/>LlamaModel"]
root --> n1
n2["embed_tokens<br/>Embedding · vocab→d_model"]
n1 --> n2
n3["layers<br/>LlamaDecoderLayer × 30"]
n1 --> n3
n4["norm<br/>LlamaRMSNorm · d_model"]
n1 --> n4
n5["lm_head<br/>Linear · d_model→vocab"]
root --> n5
```

## 模块结构（单层展开 layer 0）

```mermaid
graph TD
L["LlamaDecoderLayer (layer 0)"]
n1["self_attn<br/>LlamaAttention"]
L --> n1
n2["q_proj<br/>Linear · d_model→d_model"]
n1 --> n2
n3["k_proj<br/>Linear · d_model→d_kv"]
n1 --> n3
n4["v_proj<br/>Linear · d_model→d_kv"]
n1 --> n4
n5["o_proj<br/>Linear · d_model→d_model"]
n1 --> n5
n6["rotary_emb<br/>LlamaRotaryEmbedding"]
n1 --> n6
n7["mlp<br/>LlamaMLP"]
L --> n7
n8["gate_proj<br/>Linear · d_model→d_ff"]
n7 --> n8
n9["up_proj<br/>Linear · d_model→d_ff"]
n7 --> n9
n10["down_proj<br/>Linear · d_ff→d_model"]
n7 --> n10
n11["act_fn<br/>SiLUActivation"]
n7 --> n11
n12["input_layernorm<br/>LlamaRMSNorm · d_model"]
L --> n12
n13["post_attention_layernorm<br/>LlamaRMSNorm · d_model"]
L --> n13
```

## 前向数据流（单 Block）

```mermaid
graph TD
  ids["input_ids [B,S]"] --> emb["embed_tokens<br/>[B,S]→[B,S,d_model]"]
  emb --> hin["h [B,S,d_model]"]
  hin --> ln1["input_layernorm<br/>→[B,S,d_model]"]
  ln1 --> q["q_proj<br/>→[B,S,d_model]"]
  ln1 --> k["k_proj<br/>→[B,S,d_kv]"]
  ln1 --> v["v_proj<br/>→[B,S,d_kv]"]
  q --> rope["+RoPE"]
  k --> rope
  rope --> att["Attention(GQA)<br/>n_heads×d_head, n_kv_heads<br/>softmax(QKᵀ/√d_head)·V"]
  v --> att
  att --> o["o_proj<br/>→[B,S,d_model]"]
  o --> a1(("+ residual"))
  hin -.->|skip| a1
  a1 --> ln2["post_attention_layernorm"]
  ln2 --> g["gate_proj<br/>→[B,S,d_ff]"]
  ln2 --> u["up_proj<br/>→[B,S,d_ff]"]
  g --> act["SiLU(gate)×up"]
  u --> act
  act --> dn["down_proj<br/>→[B,S,d_model]"]
  dn --> a2(("+ residual"))
  a1 -.->|skip| a2
  a2 --> rep["↻ 重复 × 30"]
  rep --> fn["final RMSNorm<br/>[B,S,d_model]"]
  fn --> lm["lm_head<br/>[B,S]→[B,S,vocab]"]
```

## 尺寸符号说明

| 符号 | 含义 | 取值 |
|---|---|---|
| `B` | 批大小(运行时) | — |
| `S` | 序列长度(运行时) | — |
| `d_model` | 隐藏维度 | 576 |
| `d_ff` | FFN 中间维度 | 1536 |
| `n_heads` | 注意力头数 | 9 |
| `n_kv_heads` | KV 头数(GQA) | 3 |
| `d_head` | 单头维度 | 64 |
| `d_kv` | KV 投影维度 | 192 |
| `vocab` | 词表大小 | 49152 |
| `n_layers` | 层数 | 30 |

<!-- model=LlamaForCausalLM type=llama total_params=134515008 -->