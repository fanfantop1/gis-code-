import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import savgol_filter
import pandas as pd



df = pd.read_excel( r"C:\Users\fanfan\Desktop\R.xlsx")
wavelengths = df.iloc[:, 0].values  # 第一列是波长
spectra = df.iloc[:, 1:].values.T   # 其他列是样本数据
n_samples = 1
spectra = np.random.rand(n_samples, len(wavelengths))

# 添加模拟吸收特征



# 2. 计算导数（使用Savitzky-Golay方法，推荐）
def calculate_derivatives(spectra, wavelengths):
    """计算一阶和二阶导数"""
    first_deriv = np.zeros_like(spectra)
    second_deriv = np.zeros_like(spectra)

    for i in range(spectra.shape[0]):
        # 一阶导数
        first_deriv[i] = savgol_filter(spectra[i], window_length=11, polyorder=2, deriv=1)
        # 二阶导数
        second_deriv[i] = savgol_filter(spectra[i], window_length=11, polyorder=2, deriv=2)

    return first_deriv, second_deriv


# 3. 执行计算
first_deriv, second_deriv = calculate_derivatives(spectra, wavelengths)

# 4. 可视化结果
plt.figure(figsize=(10, 8))

# 绘制第一个样本
sample_idx = 0

# 原始光谱
plt.subplot(3, 1, 1)
plt.plot(wavelengths, spectra[sample_idx], 'b-', linewidth=2)
plt.title('原始光谱反射率')
plt.ylabel('反射率')
plt.grid(True, alpha=0.3)

# 一阶导数
plt.subplot(3, 1, 2)
plt.plot(wavelengths, first_deriv[sample_idx], 'r-', linewidth=2)
plt.title('一阶导数 (dR/dλ)')
plt.ylabel('dR/dλ')
plt.grid(True, alpha=0.3)

# 二阶导数
plt.subplot(3, 1, 3)
plt.plot(wavelengths, second_deriv[sample_idx], 'g-', linewidth=2)
plt.title('二阶导数 (d²R/dλ²)')
plt.xlabel('波长 (nm)')
plt.ylabel('d²R/dλ²')
plt.grid(True, alpha=0.3)

plt.tight_layout()
plt.show()

# 5. 打印关键信息
print(f"数据形状: {spectra.shape}")
print(f"波长范围: {wavelengths[0]} - {wavelengths[-1]} nm")
print(f"导数计算完成!")