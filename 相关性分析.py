
from 数据转换 import *

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial']
plt.rcParams['axes.unicode_minus'] = False

# 读取光谱数据（第一个工作表）
df = pd.read_excel(r"C:\Users\fanfan\Desktop\R.xlsx", sheet_name=0)
wavelengths = df.iloc[:, 0].values
sample_names = df.columns[1:]  # 获取样本名称
R_data = df.iloc[:, 1:].values.T  # 转置，每行是一个样本

# 读取目标变量数据：水溶性盐（第二个工作表）
df_target = pd.read_excel(r"C:\Users\fanfan\Desktop\R.xlsx", sheet_name=1)
df_target.columns = ['样品', '水溶性盐']  # 设置列名

# 按照光谱数据的样本顺序匹配目标变量
y_dict = dict(zip(df_target['样品'], df_target['水溶性盐']))
y = np.array([y_dict.get(name, np.nan) for name in sample_names])

# 检查是否有缺失值
if np.any(np.isnan(y)):
    print(f"警告：有 {np.sum(np.isnan(y))} 个样本缺少目标变量数据")
    # 只保留有目标变量的样本
    valid_mask = ~np.isnan(y)
    R_data = R_data[valid_mask]
    y = y[valid_mask]
    print(f"过滤后剩余 {len(y)} 个有效样本")

print(f"数据加载完成：{R_data.shape[0]}个样本，{len(wavelengths)}个波长点")
print(f"目标变量：水溶性盐，范围 {y.min():.2f} - {y.max():.2f}")


# 定义数学变换函数
def apply_transformations(R):
    """
    应用各种数学变换到反射率数据R
    返回字典，键为变换名称
    """
    transformations = {}

    # 基本变换
    transformations['R'] = R
    transformations['1/R'] = 1 / (R + 1e-10)  # 避免除零
    transformations['lgR'] = np.log10(R + 1e-10)
    transformations['lg(1/R)'] = np.log10(1 / (R + 1e-10))

    # 一阶导数（使用差分近似）
    transformations["R'"] = np.gradient(R, axis=1)
    transformations["(1/R)'"] = np.gradient(1 / (R + 1e-10), axis=1)
    transformations["lg'R"] = np.gradient(np.log10(R + 1e-10), axis=1)
    transformations["lg'(1/R)"] = np.gradient(np.log10(1 / (R + 1e-10)), axis=1)

    # 二阶导数
    transformations["R''"] = np.gradient(np.gradient(R, axis=1), axis=1)
    transformations["(1/R)''"] = np.gradient(np.gradient(1 / (R + 1e-10), axis=1), axis=1)
    transformations["lg''R"] = np.gradient(np.gradient(np.log10(R + 1e-10), axis=1), axis=1)
    transformations["lg''(1/R)"] = np.gradient(np.gradient(np.log10(1 / (R + 1e-10)), axis=1), axis=1)

    return transformations


# 应用变换
transformations = apply_transformations(R_data)


# 计算每个变换与目标变量的相关性
def calculate_correlations(transformations, y):
    """
    计算每个波长处每个变换与目标变量y的相关系数
    """
    correlation_matrix = []
    transform_names = []

    ordered_names = [
        "lg''(1/R)", "lg''R", "(1/R)''", "R''",
        "lg'(1/R)", "lg'R", "(1/R)'", "R'",
        "lg(1/R)", "lgR", "1/R", "R"
    ]

    for name in ordered_names:
        data = transformations[name]
        correlations = []

        # 对每个波长计算相关系数
        for i in range(data.shape[1]):
            corr = np.corrcoef(data[:, i], y)[0, 1]
            correlations.append(corr)

        correlation_matrix.append(correlations)
        transform_names.append(name)

    return np.array(correlation_matrix), transform_names


# 计算相关系数矩阵
correlation_matrix, transform_names = calculate_correlations(transformations, y)

# 绘制热力图
fig, ax = plt.subplots(figsize=(14, 8))

# 创建热力图数据
# 为了匹配图片效果，我们只显示显著相关的区域
threshold = 0  # 相关系数阈值（降低以显示更多相关性）
correlation_matrix_masked = correlation_matrix.copy()
correlation_matrix_masked[np.abs(correlation_matrix_masked) < threshold] = np.nan

# 绘制每个变换的相关性
for i, (correlations, name) in enumerate(zip(correlation_matrix_masked, transform_names)):
    # 将相关性数据分段绘制（只绘制非NaN的连续段）
    valid_indices = ~np.isnan(correlations)

    if np.any(valid_indices):
        # 找到连续的非NaN段
        segments = []
        start = None

        for j, is_valid in enumerate(valid_indices):
            if is_valid and start is None:
                start = j
            elif not is_valid and start is not None:
                segments.append((start, j))
                start = None

        if start is not None:
            segments.append((start, len(valid_indices)))

        # 绘制每个段
        for start, end in segments:
            wave_segment = wavelengths[start:end]
            corr_segment = correlations[start:end]

            # 使用颜色映射
            colors = plt.cm.RdBu_r((corr_segment + 0.6) / 1.2)  # 标准化到[0,1]

            # 绘制条形
            for k in range(len(wave_segment) - 1):
                ax.barh(i, wave_segment[k + 1] - wave_segment[k],
                        left=wave_segment[k],
                        height=0.8,
                        color=colors[k],
                        edgecolor='none')

# 设置y轴
ax.set_yticks(range(len(transform_names)))
ax.set_yticklabels(transform_names, fontsize=11)
ax.set_ylim(-0.5, len(transform_names) - 0.5)

# 设置x轴
ax.set_xlabel('波长', fontsize=12, fontweight='bold')
ax.set_xlim(wavelengths.min(), wavelengths.max())

# 设置y轴标签
ax.set_ylabel('数学变换', fontsize=12, fontweight='bold')

# 添加颜色条
sm = plt.cm.ScalarMappable(cmap=plt.cm.RdBu_r,
                           norm=plt.Normalize(vmin=-0.6, vmax=0.6))
sm.set_array([])
cbar = plt.colorbar(sm, ax=ax, pad=0.02)
cbar.set_label('r', fontsize=12, fontweight='bold')
cbar.set_ticks([-0.6, -0.18, 0, 0.18, 0.6])

# 网格
ax.grid(True, axis='x', alpha=0.3, linestyle='--', linewidth=0.5)

# 调整布局
plt.tight_layout()
plt.savefig('transformation_correlation_heatmap.png', dpi=300, bbox_inches='tight')
print("图片已保存为 transformation_correlation_heatmap.png")
plt.show()