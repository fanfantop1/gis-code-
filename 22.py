import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
from scipy.stats import pearsonr
data = pd.read_excel(r"C:\Users\fanfan\Desktop\R.xlsx")
data1 = pd.read_excel(r"C:\Users\fanfan\Desktop\R.xlsx",sheet_name=1)

data3 = pd.read_excel(r"C:\Users\fanfan\Desktop\1.xlsx")

salinity= data1.iloc[:, 1].values
reflectance = data3.iloc[:, :].values.T


# 如果没有波长数据，创建波长数组
wavelengths = data.iloc[:,0].values



# 假设你的数据格式：
# salinity: 形状为 (120,) 的盐碱度数据
# reflectance: 形状为 (120, 1748) 的反射率数据，120个样本，1748个波段
# wavelengths: 形状为 (1748,) 的波长数据，从400到2400nm

# 创建波长数组（1748个点，从400到2400nm）


# 定义数学变换函数
def apply_transformations(reflectance):
    """对反射率数据应用各种数学变换"""
    R = reflectance
    transformations = {
        'R': R,
        '1/R': 1 / (R + 1e-8),  # 加小值避免除零
        'lgR': np.log10(R + 1e-8),
        'lg(1/R)': np.log10(1/(R + 1e-8)),
        "R'": np.gradient(R, axis=1),  # 一阶导数
        "(1/R)'": np.gradient(1/(R + 1e-8), axis=1),
        "lg'R": np.gradient(np.log10(R + 1e-8), axis=1),
        "lg'(1/R)": np.gradient(np.log10(1/(R + 1e-8)), axis=1),
        "R''": np.gradient(np.gradient(R, axis=1), axis=1),  # 二阶导数
        "(1/R)''": np.gradient(np.gradient(1/(R + 1e-8), axis=1), axis=1),
        "lg''R": np.gradient(np.gradient(np.log10(R + 1e-8), axis=1), axis=1),
        "lg''(1/R)": np.gradient(np.gradient(np.log10(1/(R + 1e-8)), axis=1), axis=1)
    }
    return transformations

# 应用变换并计算相关系数
transformations = apply_transformations(reflectance)
correlation_results = {}

for name, transformed_data in transformations.items():
    correlations = []
    for i in range(transformed_data.shape[1]):  # 对每个波段 (1748个)
        corr, _ = pearsonr(transformed_data[:, i], salinity)
        correlations.append(corr)
    correlation_results[name] = np.array(correlations)

# 绘图
plt.figure(figsize=(12, 8))

# 定义变换顺序（按你提供的顺序）
transform_order = [
    "lg''(1/R)", "lg''R", "(1/R)''", "R''",
    "lg'(1/R)", "lg'R", "(1/R)'", "R'",
    "lg(1/R)", "lgR", "1/R", "R"
]

# 绘制每条曲线
colors = plt.cm.viridis(np.linspace(0, 1, len(transform_order)))
for i, transform_name in enumerate(transform_order):
    plt.plot(wavelengths, correlation_results[transform_name],
             label=transform_name, color=colors[i], linewidth=1)

plt.xlabel('Wavelength (nm)')
plt.ylabel('Correlation Coefficient (r)')
plt.title('Correlation between Salinity and Spectral Transformations')
plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
plt.grid(True, alpha=0.3)
plt.xlim(400, 2400)
plt.ylim(-0.6, 0.6)

plt.tight_layout()
plt.show()


