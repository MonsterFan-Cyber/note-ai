"""Single radix-2 DIT butterfly in the last stage of a real 8-point DFT."""
from pathlib import Path
import numpy as np
from note_draw import Page, label, arrow, space, BLUE, TEAL, MINT, SAND, INK, GOLD, SKY

out = Path(__file__).resolve().parent
x = np.array([4,3,1,0,1,0,1,1])
N, k = len(x), 2
E, O = [np.fft.fft(v)[k] for v in (x[::2], x[1::2])]
w = np.exp(-2j*np.pi*k/N)
T = w*O
Y = [E+T,E-T]
bins = [k,k+N//2]
np.testing.assert_allclose(Y, np.fft.fft(x)[bins], atol=1e-14)
np.testing.assert_allclose(Y, np.exp(-2j*np.pi/N*np.outer(bins, np.arange(N)))@x, atol=1e-14)
np.testing.assert_allclose(Y[1], Y[0].conjugate())
print("Butterfly:", E,O,w,T,Y)

def number(z):
    a,b = np.rint([z.real,z.imag]).astype(int)
    np.testing.assert_allclose(a+1j*b,z,atol=1e-12)
    if not b:
        return str(a)
    sign = "-" if b < 0 else "+" if a else ""
    return (str(a) if a else "") + sign + (str(abs(b)) if abs(b)!=1 else "") + "i"

p = Page("SIGNAL PROCESSING    /    RADIX-2 FFT", "FFT 蝶形运算用一次复乘得到两个频点",
         rf"教学示例  ·  8 点按时间抽取的正向 FFT，末级取 k = {k}。输入 x = [{','.join(map(str,x))}]，下标从 0 开始。",height=5.65)
ax = p.panel(0, r"偶数下标与奇数下标各做 4 点 DFT，得到 本轮的偶支路和奇支路输入",
             rf"$W_8^2=e^{{-2\pi i\cdot 2/8}}={number(w)}\qquad\qquad T=W_8^2 O_2={number(T)}$")
space(ax,(0,12),(0,3.2))
a,b = 0.62,2.58
for y,str_,color in [(b,rf"$E_2={number(E)}$",BLUE),(a,rf"$O_2={number(O)}$",TEAL)]:
    label(ax,1.35,y,str_,color,17,ha="right")
arrow(ax,(1.48,b),(3.62,b),BLUE)
arrow(ax,(1.48,a),(2.12,a),TEAL)
ax.scatter(2.42,a,s=1100,color=SAND,edgecolors=GOLD,zorder=3)
label(ax,2.42,a,r"$\times$",GOLD,16)
label(ax,2.42,a+.52,rf"${number(w)}$",GOLD,15)
arrow(ax,(2.70,a),(3.62,a),TEAL)
for y,c,op,fill,idx in [(b,BLUE,"+",SKY,0),(a,TEAL,"-",MINT,1)]:
    ax.scatter(3.72,y,s=73,color=c,zorder=6)
    arrow(ax,(3.72,y),(8.05,y),c)
    arrow(ax,(3.72,y),(8.07,3.2-y+(.115 if y==b else -.115)),c)
    ax.scatter(8.36,y,s=1200,color=fill,edgecolors=INK,zorder=3)
    label(ax,8.36,y,"$"+op+"$",INK,17)
    arrow(ax,(8.65,y),(9.18,y),INK)
    label(ax,9.28,y,rf"$X_{{{bins[idx]}}}={number(Y[idx])}$",INK,16,ha="left")
    label(ax,6.1,y+(.33 if y==b else -.34),rf"$E_2 {op} T$",INK,15)
label(ax,3.72,a+.36,r"$T$",TEAL,14)
label(ax,3.72,b-.36,r"$E_2$",BLUE,14)
p.save(out/"fft", proof=out/"proofs")


