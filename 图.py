import matplotlib.pyplot as plt
import numpy as np

plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

# ========== 图1：市场规模水平条形图 ==========
fig1, ax1 = plt.subplots(figsize=(8,5))
regions = ['新疆全区', '三大核心绿洲\n(渭-库/天山北麓/塔河)', '全国干旱半干旱区']
market_size = [5.2, 2.1, 25.0]  # 单位：亿元
colors = ['#2c7bb6', '#fdae61', '#d73027']
ax1.barh(regions, market_size, color=colors)
ax1.set_xlabel('市场规模（亿元）', fontsize=12)
ax1.set_title('干旱区地下水智能化管理市场规模', fontsize=14, fontweight='bold')
for i, (region, size) in enumerate(zip(regions, market_size)):
    ax1.text(size + 0.5, i, f'{size}亿', va='center', fontsize=10)
ax1.set_xlim(0, 28)
plt.tight_layout()
plt.savefig('market_size.png', dpi=150)
plt.show()

# ========== 图2：竞争格局矩阵气泡图 ==========
fig2, ax2 = plt.subplots(figsize=(8,6))
# 竞品坐标 (落地能力, 技术先进性)  分值1-10
competitors = {
    '科研院校': (3, 9),
    '传统水务企业': (7, 3),
    '科技初创企业': (5, 7),
    '本项目': (8, 9)
}
for name, (x, y) in competitors.items():
    size = 800 if name == '本项目' else 500
    color = 'red' if name == '本项目' else 'gray'
    ax2.scatter(x, y, s=size, c=color, alpha=0.7, edgecolors='black')
    ax2.annotate(name, (x, y), xytext=(5,5), textcoords='offset points', fontsize=10, fontweight='bold' if name=='本项目' else 'normal')
ax2.set_xlabel('落地能力（市场渠道/工程化）', fontsize=11)
ax2.set_ylabel('技术先进性（AI/水文耦合）', fontsize=11)
ax2.set_title('市场竞争格局：本项目定位“双高”', fontsize=14, fontweight='bold')
ax2.set_xlim(0, 10)
ax2.set_ylim(0, 10)
ax2.grid(alpha=0.3)
plt.tight_layout()
plt.savefig('competition_matrix.png', dpi=150)
plt.show()

# ========== 图3：客户痛点雷达图 ==========
fig3, ax3 = plt.subplots(figsize=(7,7), subplot_kw=dict(polar=True))
pain_points = ['稀疏样本\n精准反演', '静态评价\nvs动态管理', '数据驱动\n物理脱节', '基层数据\n基础薄弱', '无实际\n落地案例']
# 痛点严重程度（1-10，越高越痛）
severity = [9.5, 8.5, 9.0, 8.0, 8.5]
angles = np.linspace(0, 2*np.pi, len(pain_points), endpoint=False).tolist()
severity += severity[:1]
angles += angles[:1]
ax3.plot(angles, severity, 'o-', linewidth=2, color='#d73027')
ax3.fill(angles, severity, alpha=0.25, color='#d73027')
ax3.set_xticks(angles[:-1])
ax3.set_xticklabels(pain_points, fontsize=9)
ax3.set_ylim(0, 10)
ax3.set_yticks([2,4,6,8,10])
ax3.set_yticklabels(['2','4','6','8','10'], fontsize=8)
ax3.set_title('目标客户核心痛点雷达图（严重程度）', fontsize=12, fontweight='bold', pad=20)
plt.tight_layout()
plt.savefig('pain_points_radar.png', dpi=150)
plt.show()

# ========== 图4：落地障碍与对策热力图（表格形式） ==========
fig4, ax4 = plt.subplots(figsize=(8,3))
ax4.axis('off')
# 定义表格数据
columns = ['落地障碍', '针对性优化措施']
data = [
    ['产品适配：数据基础薄弱、操作门槛高、缺乏区域定制', '轻量化与定制化改造'],
    ['市场接受：客户观望、预算有限、无实际案例', '打造试点标杆+灵活合作策略'],
    ['服务体系：线下服务缺失、市场教育不足', '精准市场教育+全流程本地化服务']
]
# 创建表格
table = ax4.table(cellText=data, colLabels=columns, loc='center', cellLoc='left', colWidths=[0.5, 0.4])
table.auto_set_font_size(False)
table.set_fontsize(10)
table.scale(1, 2)
ax4.set_title('落地障碍与优化措施对应表', fontsize=12, fontweight='bold', y=1.1)
plt.tight_layout()
plt.savefig('barriers_solutions.png', dpi=150)
plt.show()