import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import pearsonr
import pywt
import os

# ================== 设置路径 ==================
data_dir = r'C:\Users\fanfan\Desktop'
cr_file = os.path.join(data_dir, 'reflectance_cleaned_sg_smoothed.xlsx')
spec_file = os.path.join(data_dir, 'zhongD.xlsx')
output_dir = os.path.join(data_dir, 'results_zhongD_final')
os.makedirs(output_dir, exist_ok=True)

print("开始处理 zhongD ...")

# 读取铬含量
cr_df = pd.read_excel(cr_file, header=None)
cr_sample_ids = cr_df.iloc[:, 0].astype(str).values
cr_values = cr_df.iloc[:, 1].values
cr_data = pd.DataFrame({'SampleID': cr_sample_ids, 'Cr': cr_values})

# 读取光谱数据
spec_df = pd.read_excel(spec_file, header=None)

# 判断数据结构并提取
if spec_df.shape[0] > spec_df.shape[1]:
    sample_ids_spec = spec_df.iloc[0, 1:].astype(str).values
    bands_raw = spec_df.iloc[1:, 0].values
    data = spec_df.iloc[1:, 1:].values.T
else:
    sample_ids_spec = spec_df.iloc[1:, 0].astype(str).values
    bands_raw = spec_df.iloc[0, 1:].values
    data = spec_df.iloc[1:, 1:].values

# 波段处理
bands = pd.to_numeric(bands_raw, errors='coerce')
if isinstance(bands, pd.Series):
    bands = bands.values
valid = ~np.isnan(bands)
if not np.all(valid):
    print(f"移除 {np.sum(~valid)} 个无效波段")
    bands = bands[valid]
    data = data[:, valid]

spec_clean = pd.DataFrame(data, index=sample_ids_spec, columns=bands)
merged = pd.merge(cr_data, spec_clean, left_on='SampleID', right_index=True, how='inner')

if len(merged) != 120:
    print("合并后样本数不是120，请检查样本ID是否一致！")
    exit()

y = merged['Cr'].values
X = merged.iloc[:, 2:].values
bands_used = merged.columns[2:].values.astype(float)

# 小波参数
scales = np.arange(2, 8)
wavelet = 'mexh'
n_scales = len(scales)
n_samples, n_bands = X.shape

# 小波变换
print("正在进行连续小波变换...")
X_cwt = np.zeros((n_samples, n_scales, n_bands))
for i in range(n_samples):
    coef, _ = pywt.cwt(X[i], scales, wavelet)
    X_cwt[i] = coef
print("小波变换完成。")

# 计算相关系数
print("计算相关系数...")
corr_matrix = np.zeros((n_scales, n_bands))
for s in range(n_scales):
    for b in range(n_bands):
        r, _ = pearsonr(X_cwt[:, s, b], y)
        corr_matrix[s, b] = r
print("相关系数计算完成。")

# 绘制曲线图
plt.figure(figsize=(12, 6))
colors = plt.cm.viridis(np.linspace(0, 1, n_scales))
for s in range(n_scales):
    plt.plot(bands_used, corr_matrix[s], color=colors[s],
             label=f'Scale {scales[s]}', linewidth=1.5)
plt.axhline(0, color='black', linestyle='--', linewidth=0.8)
plt.xlabel('Wavelength (nm)', fontsize=12)
plt.ylabel('Correlation coefficient with Cr', fontsize=12)
plt.title(f'CWT ({wavelet}) correlation - zhongD (Best |r| = {np.max(np.abs(corr_matrix)):.3f})', fontsize=13)
plt.legend(loc='best')
plt.grid(True, alpha=0.6)

# 标注最大点
max_idx = np.unravel_index(np.argmax(np.abs(corr_matrix)), corr_matrix.shape)
max_r = corr_matrix[max_idx]
max_band = bands_used[max_idx[1]]
plt.annotate(f'Max |r| = {abs(max_r):.3f}\nScale {scales[max_idx[0]]}\n{max_band:.1f} nm',
             xy=(max_band, max_r), xytext=(max_band+50, max_r+0.1 if max_r>0 else max_r-0.15),
             arrowprops=dict(arrowstyle='->'), fontsize=10,
             bbox=dict(boxstyle='round', fc='yellow', alpha=0.5))

plt.tight_layout()
plot_path = os.path.join(output_dir, 'correlation_plot.png')
plt.savefig(plot_path, dpi=300)
plt.show()
print(f"图表已保存至：{plot_path}")

# 保存相关系数矩阵
corr_path = os.path.join(output_dir, 'corr_matrix.csv')
np.savetxt(corr_path, corr_matrix, delimiter=',')
print(f"相关系数矩阵已保存至：{corr_path}")

# 保存前10个高相关波段信息
flat_indices = np.argsort(np.abs(corr_matrix), axis=None)[-10:][::-1]
top_positions = np.unravel_index(flat_indices, corr_matrix.shape)
top_scales = scales[np.array(top_positions[0])]
top_bands = bands_used[np.array(top_positions[1])]
top_values = corr_matrix[top_positions]

print("\n绝对值最大的10个相关系数：")
for i in range(10):
    print(f"  尺度 {top_scales[i]}, 波段 {top_bands[i]:.1f} nm, r = {top_values[i]:.3f}")

with open(os.path.join(output_dir, 'top_correlations.txt'), 'w') as f:
    f.write("尺度\t波段(nm)\t相关系数\n")
    for i in range(10):
        f.write(f"{top_scales[i]}\t{top_bands[i]:.1f}\t{top_values[i]:.3f}\n")
print("前10个高相关波段信息已保存。")