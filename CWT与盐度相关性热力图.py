import pywt
from 数据转换 import *


plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial']
plt.rcParams['axes.unicode_minus'] = False


df = pd.read_excel(r"C:\Users\fanfan\Desktop\R.xlsx", sheet_name=0)
wavelengths = df.iloc[:, 0].values
sample_names = df.columns[1:]
R_data = df.iloc[:, 1:].values.T


df_target = pd.read_excel(r"C:\Users\fanfan\Desktop\R.xlsx", sheet_name=1)
df_target.columns = ['样品', '水溶性盐']


y_dict = dict(zip(df_target['样品'], df_target['水溶性盐']))
y = np.array([y_dict.get(name, np.nan) for name in sample_names])


if np.any(np.isnan(y)):
    print(f"警告：有 {np.sum(np.isnan(y))} 个样本缺少目标变量数据")
    # 只保留有目标变量的样本
    valid_mask = ~np.isnan(y)
    R_data = R_data[valid_mask]
    y = y[valid_mask]
    sample_names = sample_names[valid_mask]
    print(f"过滤后剩余 {len(y)} 个有效样本")

print(f"数据加载完成：{R_data.shape[0]}个样本，{len(wavelengths)}个波长点")
print(f"目标变量：水溶性盐，范围 {y.min():.2f} - {y.max():.2f}")



def continuous_wavelet_transform(data, scales=np.arange(np.log2(2),np.log2(2**12)), wavelet='mexh'):
    """
    对数据进行连续小波变换
    参数:
        data: 光谱数据矩阵 (样本数 × 波长数)
        scales: 尺度范围
        wavelet: 小波基函数
    返回:
        cwt_matrix: 小波系数矩阵 (样本数 × 尺度数 × 波长数)
    """
    n_samples, n_wavelengths = data.shape
    n_scales = len(scales)

    # 初始化小波系数矩阵
    cwt_matrix = np.zeros((n_samples, n_scales, n_wavelengths))

    print("正在进行连续小波变换...")
    for i in range(n_samples):
        if i % 10 == 0:
            print(f"处理第 {i + 1}/{n_samples} 个样本")

        signal_data = data[i, :]

        # 对每个样本进行连续小波变换
        coefficients, frequencies = pywt.cwt(signal_data, scales, wavelet)
        cwt_matrix[i, :, :] = coefficients

    print("连续小波变换完成！")
    return cwt_matrix, scales



print("使用原始反射率数据(R)进行连续小波变换...")



dsd = np.gradient(1 / (R_data + 1e-10), axis=1)
lgrd = np.gradient(np.log10(R_data), axis=1)
rd =  np.gradient(np.log10(1/R_data + 1e-10), axis=1)

cwt_coefficients, scales = continuous_wavelet_transform(R_data)



def calculate_cwt_correlations(cwt_coefficients, y):
    """
    计算每个尺度和每个波长处的小波系数与目标变量的相关性
    返回:
        correlation_matrix: 相关性矩阵 (尺度数 × 波长数)
    """
    n_scales, n_wavelengths = cwt_coefficients.shape[1], cwt_coefficients.shape[2]
    correlation_matrix = np.zeros((n_scales, n_wavelengths))

    print("计算相关性...")
    for i in range(n_scales):
        for j in range(n_wavelengths):

            cwt_values = cwt_coefficients[:, i, j]
            corr = np.corrcoef(cwt_values, y)[0, 1]
            correlation_matrix[i, j] = corr

    return correlation_matrix



correlation_matrix = calculate_cwt_correlations(cwt_coefficients, y)


fig, ax = plt.subplots(figsize=(14, 8))


threshold = 0
correlation_matrix_masked = correlation_matrix.copy()
correlation_matrix_masked[np.abs(correlation_matrix_masked) < threshold] = np.nan


X, Y = np.meshgrid(wavelengths, scales)


im = ax.pcolormesh(X, Y, correlation_matrix_masked,
                   cmap='RdBu_r',
                   shading='auto',
                   vmin=-0.6, vmax=0.6)


ax.set_xlabel('波长 (nm)', fontsize=12, fontweight='bold')
ax.set_ylabel('尺度', fontsize=12, fontweight='bold')
ax.set_ylim(scales.min(), scales.max())
ax.set_xlim(wavelengths.min(), wavelengths.max())

ax.set_yticks(scales)
ax.set_yticklabels([f'{int(scale)}' for scale in scales])


cbar = plt.colorbar(im, ax=ax, pad=0.02)
cbar.set_label('相关系数 (r)', fontsize=12, fontweight='bold')
cbar.set_ticks([-0.6, -0.3, 0, 0.3, 0.6])


ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.5)


plt.title('连续小波变换系数与盐度的相关性分析',
          fontsize=14, fontweight='bold', pad=20)

# 调整布局
plt.tight_layout()
plt.savefig('cwt_correlation_heatmap.png', dpi=300, bbox_inches='tight')
print("图片已保存为 cwt_correlation_heatmap.png")
plt.show()



# 找出相关性最强的尺度和波长位置
max_corr_idx = np.unravel_index(np.argmax(np.abs(correlation_matrix)), correlation_matrix.shape)
max_corr_scale = scales[max_corr_idx[0]]
max_corr_wavelength = wavelengths[max_corr_idx[1]]
max_corr_value = correlation_matrix[max_corr_idx]

print(f"最强相关性位置: 尺度 {max_corr_scale}, 波长 {max_corr_wavelength:.1f} nm")
print(f"最强相关性值: {max_corr_value:.3f}")