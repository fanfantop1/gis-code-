import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os
import pywt

# ===================== 路径配置 =====================
desktop = os.path.join(os.path.expanduser("~"), "Desktop")
# 请确保你的桌面上有名为 reflectance_cleaned_sg_smoothed.csv 的文件
input_path = os.path.join(desktop, "reflectance_cleaned_sg_smoothed.csv")
csv_folder = os.path.join(desktop, "CWT_10Scales_CSV")
fig_out = os.path.join(desktop, "CWT_10Scales_2x5_Paper_numpy.png")
os.makedirs(csv_folder, exist_ok=True)

# ===================== 读取数据 =====================
print("正在读取数据...")
df = pd.read_csv(input_path)
wavelength = df.iloc[:, 0].values
spectra = df.iloc[:, 1:].values
n_wave, n_samples = spectra.shape
sample_names = df.columns[1:].tolist()


# ===================== 参数设置 =====================
# 根据需求生成的 10 个平滑大尺度
scales = np.array([10 * i for i in range(2, 12)])
level = 8   #逼近层数
# ===================== 自定义 CWT 核心引擎  =====================
def custom_discrete_cwt(signal, scales, wavelet_name='bior1.5'):
    """
    提取 bior1.5 的波形 -> 尺度拉伸 -> 插值重采样 -> 能量归一化 -> 卷积相乘
    """
    wav = pywt.Wavelet(wavelet_name)

    # 提取离散小波连续逼近波形
    _, psi, _, _, x_val = wav.wavefun(level)

    out = np.zeros((len(scales), len(signal)))
    for i, scale in enumerate(scales):
        # 1. 尺度拉伸
        x_scaled = x_val * scale

        # 2. 重新采样
        x_new = np.arange(np.floor(x_scaled[0]), np.ceil(x_scaled[-1]) + 1)
        w = np.interp(x_new, x_scaled, psi)

        # 3. 能量归一化
        w = w / np.sqrt(scale)

        # 4. 一维卷积（翻转滤波器）
        out[i] = np.convolve(signal, w[::-1], mode='same')

    return out




# ===================== 计算所有样本的CWT =====================
print("正在使用 Numpy 手工卷积计算10个尺度的CWT系数 ...")
all_coefs = np.zeros((10, n_samples, n_wave))

for i in range(n_samples):

    all_coefs[:, i, :] = custom_discrete_cwt(spectra[:, i], scales, 'bior1.5')

# ===================== 保存每个尺度的CSV =====================
print("正在保存CSV文件...")
for idx, s in enumerate(scales):
    scale_data = all_coefs[idx].T
    df_out = pd.DataFrame(scale_data, columns=sample_names)
    df_out.insert(0, "Wavelength(nm)", wavelength)
    # 文件名对应 CWT-1 到 CWT-10
    df_out.to_csv(os.path.join(csv_folder, f"CWT_{idx + 1:02d}_Scale{s}.csv"),
                  index=False, encoding="utf-8-sig")

# ===================== 波长断点处理 =====================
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

plt.subplots_adjust(left=0.05, right=0.85, top=0.92, bottom=0.20, wspace=0.25, hspace=0.3)

colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd',
          '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf']

for ax_idx, ax in enumerate(axes):
    coef_s = all_coefs[ax_idx].T

    for sample in range(n_samples):
        sig = coef_s[:, sample]
        for j in range(len(segments) - 1):
            a, b = segments[j], segments[j + 1]
            ax.plot(wavelength[a:b], sig[a:b],
                    color=colors[sample % len(colors)], lw=0.6, alpha=0.7, linestyle='-')

    title_letter = chr(ord('a') + ax_idx)
    ax.set_title(f"({title_letter}) CWT-{ax_idx + 1}", fontsize=12)

    ax.grid(False)
    ax.tick_params(labelsize=10)

    if ax_idx % ncols == 0:
        ax.set_ylabel('Reflectance', fontsize=11)
    if ax_idx // ncols == nrows - 1:
        ax.set_xlabel('Wave length/nm', fontsize=11)

plt.savefig(fig_out, dpi=300, bbox_inches='tight')
print(f"✅ 处理完成！\n📁 各尺度CSV文件：{csv_folder}\n🖼️ 2×5组合图：{fig_out}")