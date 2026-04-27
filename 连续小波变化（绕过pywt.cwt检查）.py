import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os
import pywt

base_wavelet = pywt.DiscreteContinuousWavelet('db4')

# 第二步：基于获取到的类型创建新类，并手动添加 complex_cwt 属性
class BiorContinuousWrapper:
    """包装离散小波，伪装成连续小波让 pywt.cwt 能够调用"""
    def __init__(self, name='bior1.5'):
        self.discrete_wav = pywt.Wavelet(name)
        self.complex_cwt = False # 骗过 pywt 的检查

    def wavefun(self, level=8):
        # pywt.cwt 内部会调用 wavefun 获取连续波形近似值
        # bior 会返回 5 个值: phi_d, psi_d, phi_r, psi_r, x
        # 连续小波变换只需要 psi (小波函数) 和 x
        _, psi_d, _, _, x = self.discrete_wav.wavefun(level=level)
        return psi_d, x



# ===================== 路径配置 =====================
desktop = os.path.join(os.path.expanduser("~"), "Desktop")
input_path = os.path.join(desktop, "reflectance_cleaned_sg_smoothed.csv")
csv_folder = os.path.join(desktop, "CWT_10Scales_CSV")
fig_out = os.path.join(desktop, "CWT_10Scales_2x5_Paper.png")

os.makedirs(csv_folder, exist_ok=True)

# ===================== 读取数据 =====================
df = pd.read_csv(input_path)
wavelength = df.iloc[:, 0].values
spectra = df.iloc[:, 1:].values
n_wave, n_samples = spectra.shape
sample_names = df.columns[1:].tolist()

# ===================== 连续小波变换参数 =====================
# 文献中这种跨度极大的平滑效果，通常使用 'gaus1' (一阶高斯) 或 'mexh' (墨西哥帽)
# 此处采用标准的线性 1-10 尺度。如果发现你的 CWT-10 波形没有图中那么平滑，
# 可以将尺度改为指数型： scales = np.array([2**i for i in range(1, 11)])
wavelet = BiorContinuousWrapper('bior1.5')
scales = np.array([10*i for i in range(2, 12)])
dt = np.mean(np.diff(wavelength))

# ===================== 计算所有样本的CWT =====================
print("正在计算10个尺度的CWT系数...")
# pywt.cwt 返回的 coefs 形状为 (n_scales, n_wave)
all_coefs = np.zeros((10, n_samples, n_wave))

for i in range(n_samples):
    coefs, freqs = pywt.cwt(spectra[:, i], scales, wavelet, sampling_period=dt)
    all_coefs[:, i, :] = coefs

# ===================== 保存每个尺度的CSV =====================
print("正在保存CSV文件...")
for idx, s in enumerate(scales):
    scale_data = all_coefs[idx].T  # 形状变为 (n_wave, n_samples)
    df_out = pd.DataFrame(scale_data, columns=sample_names)
    df_out.insert(0, "Wavelength(nm)", wavelength)
    # 文件名对应 CWT-1 到 CWT-10
    df_out.to_csv(os.path.join(csv_folder, f"CWT_{idx + 1:02d}.csv"),
                  index=False, encoding="utf-8-sig")

# ===================== 波长断点处理 =====================
# 识别大于10nm的波长间隔，将其作为剔除水汽吸收带的断点
break_points = np.where(np.diff(wavelength) > 10)[0] + 1
segments = [0] + break_points.tolist() + [n_wave]

# ===================== 2×5 组合图绘制 =====================
print("正在绘制图表...")
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['font.size'] = 11

nrows, ncols = 2, 5
fig, axes = plt.subplots(nrows, ncols, figsize=(22, 9), sharex=False, sharey=False)
axes = axes.flatten()

# 严格控制图表边距，右侧和底部预留更充足的留白空间
plt.subplots_adjust(left=0.05, right=0.85, top=0.92, bottom=0.20, wspace=0.25, hspace=0.3)

# 尽量使用易于区分的调色板
colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd',
          '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf']

for ax_idx, ax in enumerate(axes):
    coef_s = all_coefs[ax_idx].T

    # 分段绘制，避免在吸收带断点处连线
    for sample in range(n_samples):
        sig = coef_s[:, sample]
        for j in range(len(segments) - 1):
            a, b = segments[j], segments[j + 1]
            # 强制全部使用实线，提高线条的连续性和清晰度
            ax.plot(wavelength[a:b], sig[a:b],
                    color=colors[sample % len(colors)], lw=0.6, alpha=0.7, linestyle='-')

    # 子图标题 (例如: (a) CWT-1)
    title_letter = chr(ord('a') + ax_idx)
    ax.set_title(f"({title_letter}) CWT-{ax_idx + 1}", fontsize=12)

    # 关闭网格线，保持背景绝对干净
    ax.grid(False)
    ax.tick_params(labelsize=10)

    # 仅在需要的地方添加坐标轴标签
    if ax_idx % ncols == 0:
        ax.set_ylabel('Reflectance', fontsize=11)
    if ax_idx // ncols == nrows - 1:
        ax.set_xlabel('Wave length/nm', fontsize=11)

plt.savefig(fig_out, dpi=300, bbox_inches='tight')
print(f"✅ 处理完成！\n📁 各尺度CSV文件：{csv_folder}\n🖼️ 2×5组合图：{fig_out}")