import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False
data = pd.read_excel(r"C:\Users\fanfan\Desktop\R.xlsx")
# 创建数据
x = np.arange(400, 2401)
y = data.iloc[:,121].values

# 设置关键波段


# 绘制最简单的热力图
plt.figure(figsize=(12, 2))
plt.scatter(x, np.ones(len(x)), c=y, cmap='RdBu_r',
           s=10, marker='s', vmin=-0.3, vmax=0.3)
plt.colorbar(label='相关系数 r')
plt.xlim(400, 2400)
plt.yticks([])
plt.xlabel('波长 (nm)')
plt.title('光谱特征波段与 SSC 的相关性')
plt.tight_layout()
plt.show()