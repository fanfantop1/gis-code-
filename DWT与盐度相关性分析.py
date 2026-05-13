import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import pywt

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial']
plt.rcParams['axes.unicode_minus'] = False

# 读取数据
df = pd.read_excel(r"C:\Users\fanfan\Desktop\R.xlsx", sheet_name=0)
wavelengths = df.iloc[:, 0].values
R_data = df.iloc[:, 1:].values.T

df_target = pd.read_excel(r"C:\Users\fanfan\Desktop\R.xlsx", sheet_name=1)
df_target.columns = ['样品', '水溶性盐']
y_dict = dict(zip(df_target['样品'], df_target['水溶性盐']))
y = np.array([y_dict.get(name, np.nan) for name in df.columns[1:]])

# 处理NaN值
valid_mask = ~np.isnan(y)
R_data = R_data[valid_mask]
y = y[valid_mask]


coeffs_dict = {}
level = 9
wavelet = 'db9'


all_coeffs = []
for i in range(R_data.shape[0]):
    coeffs = pywt.wavedec(R_data[i, :], wavelet, level=level)
    all_coeffs.append(coeffs)


correlation_matrix = []
layer_names = []

for l in range(level, -1, -1):
    if l == level:
        layer_name = f'L{level}'  # 最低频
    else:
        layer_name = f'H{level - l}'  # 高频

    layer_coeffs = np.array([coeffs[l] for coeffs in all_coeffs])

    # 计算相关性
    correlations = []
    for j in range(layer_coeffs.shape[1]):
        coeff_values = layer_coeffs[:, j]
        if len(coeff_values) > 1 and not np.all(coeff_values == coeff_values[0]):
            corr = np.corrcoef(coeff_values, y)[0, 1]
            correlations.append(corr if np.isfinite(corr) else 0)
        else:
            correlations.append(0)

    correlation_matrix.append(correlations)
    layer_names.append(layer_name)


fig, ax = plt.subplots(figsize=(14, 8))



max_coeffs = max(len(c) for c in correlation_matrix)
wavelength_range = (wavelengths.min(), wavelengths.max())


for i, (correlations, name) in enumerate(zip(correlation_matrix, layer_names)):
    n_coeffs = len(correlations)
    pseudo_wavelengths = np.linspace(wavelength_range[0], wavelength_range[1], n_coeffs)


    bar_width = 2+(wavelength_range[1] - wavelength_range[0]) / n_coeffs


    colors = plt.cm.RdBu_r((np.array(correlations) + 1) / 2)
    for j in range(n_coeffs):
        ax.barh(i, bar_width, left=pseudo_wavelengths[j], height=0.8, color=colors[j], edgecolor='none')



ax.set_yticks(range(len(layer_names)))

ax.set_ylim(-0.5, len(layer_names) - 0.5)
ax.set_xlabel('波长', fontsize=12)
ax.set_ylabel('层数', fontsize=12)
ax.set_xlim(wavelength_range[0], wavelength_range[1])


sm = plt.cm.ScalarMappable(cmap=plt.cm.RdBu_r, norm=plt.Normalize(vmin=-0.6, vmax=0.6))
sm.set_array([])
cbar = plt.colorbar(sm, ax=ax)
cbar.set_label('相关系数 (r)')



plt.title('离散小波变换系数与盐度的相关性分析', fontsize=14)


plt.tight_layout()
plt.show()