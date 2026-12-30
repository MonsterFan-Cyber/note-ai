"""Lower Cholesky factor, one positive pivot at a time."""
from pathlib import Path
import numpy as np
from note_draw import Page, matrix, MINT, SAND, SOFT, SKY

out = Path(__file__).resolve().parent
A = np.array([[4., 2., 2.], [2., 10., 7.], [2., 7., 9.]])
assert np.array_equal(A, A.T) and np.linalg.eigvalsh(A).min() > 0
S, L = A.copy(), np.zeros_like(A)
steps = []
for k in range(len(A)):
    pivot = S[0, 0]
    assert pivot > 0
    L[k:, k] = S[:, 0] / np.sqrt(pivot)
    steps.append((S.copy(), L.copy()))
    S = S[1:, 1:] - np.outer(L[k+1:, k], L[k+1:, k])
    np.testing.assert_allclose(S, (A - L @ L.T)[k+1:, k+1:])
np.testing.assert_allclose(L, np.linalg.cholesky(A))
np.testing.assert_allclose(L @ L.T, A)
print("Cholesky:", L.tolist(), "max residual", np.max(abs(A - L @ L.T)))

p = Page("LINEAR ALGEBRA    /    CHOLESKY", r"Cholesky 分解逐列求出下三角矩阵 L",
         r"教学示例  ·  实对称正定矩阵 A = LLᵀ。首列除以黄色主元的平方根，再从蓝色子块减去列尾的外积。", cols=3, rows=2, height=8.15)
for k, (S, partial) in enumerate(steps):
    d = L[k,k]
    title = [r"A   初始矩阵", r"S₂   更新剩余子块", r"S₃   最后一个主元"][k]
    ax = p.panel(k, title, rf"$L_{{{k+1}{k+1}}}=\sqrt{{{S[0,0]:g}}}={d:g}$")
    matrix(ax, S, lambda i,j: SAND if i==j==0 else MINT if j==0 else SKY if i>0 else SOFT, size=16)
    ax.set_xlim((len(S)-3)/2,(len(S)+3)/2)
    ax.set_ylim((len(S)+3)/2,(len(S)-3)/2)
    foot = [r"$S_2=A_{2:3,2:3}-[1,1]^\mathsf{T}[1,1]$",
            rf"$S_3=[{steps[1][0][1,1]:g}-{L[2,1]:g}^2]=[{steps[2][0][0,0]:g}]$",
            r"验算通过，LLᵀ = A"][k]
    ax = p.panel(3+k, f"第 {k+1} 列   /   " + ("得到完整的 L" if k==2 else "绿色为本轮结果"), foot)
    matrix(ax, partial, lambda i,j: "white" if i<j else MINT if j==k else SOFT if j<k else "#f8f9fa", size=16)
    for i in range(3):
        for j in range(3):
            if i>=j>k:
                ax.texts[3*i+j].set_text("·")
p.save(out/"cholesky", proof=out/"proofs")



