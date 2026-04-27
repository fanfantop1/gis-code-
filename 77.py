import numpy as np
import matplotlib.pyplot as plt
import geopandas as gpd
import rasterio
from rasterio.plot import show
from shapely.geometry import LineString, Point
import fiona


class GeologicalProfile:
    def __init__(self, tin_file, geology_shp_file):
        """
        初始化地质剖面类

        Parameters:
        tin_file: TIN高程数据文件路径（支持TIFF, ASC等格式）
        geology_shp_file: 地质图SHP文件路径
        """
        self.tin_file = tin_file
        self.geology_file = geology_shp_file
        self.profile_line = None
        self.profile_data = None

    def load_tin_data(self):
        """使用rasterio加载高程数据"""
        try:
            self.tin_dataset = rasterio.open(self.tin_file)
            self.elevation_data = self.tin_dataset.read(1)

            print("高程数据加载成功")
            print(f"数据范围: {self.tin_dataset.bounds}")
            print(f"数据尺寸: {self.elevation_data.shape}")
            return True

        except Exception as e:
            print(f"加载高程数据时出错: {e}")
            return False

    def load_geology_data(self):
        """加载地质数据"""
        try:
            self.geology_gdf = gpd.read_file(self.geology_file)
            print("地质数据加载成功")
            print(f"地质图包含 {len(self.geology_gdf)} 个要素")

            # 打印可用的字段名，帮助用户识别地质类型字段
            print("可用字段:", self.geology_gdf.columns.tolist())

            # 自动检测地质类型字段
            self.geology_type_field = self.detect_geology_field()
            print(f"使用字段 '{self.geology_type_field}' 作为地质类型")

            return True

        except Exception as e:
            print(f"加载地质数据时出错: {e}")
            return False

    def detect_geology_field(self):
        """自动检测地质类型字段"""
        # 常见的地质类型字段名
        possible_fields = ['geology', 'geology_type', 'type', 'lithology',
                           'rock_type', 'GEOLOGY', 'GEOL', 'UNIT', 'formation']

        for field in possible_fields:
            if field in self.geology_gdf.columns:
                return field

        # 如果没有找到常见字段，返回第一个非几何字段
        non_geom_fields = [col for col in self.geology_gdf.columns
                           if col != 'geometry']
        if non_geom_fields:
            return non_geom_fields[0]
        else:
            return 'unknown'

    def set_profile_line(self, start_point, end_point, num_points=1000):
        """
        设置剖面线

        Parameters:
        start_point: 起点坐标 (x, y)
        end_point: 终点坐标 (x, y)
        num_points: 剖面线上的采样点数量
        """
        self.profile_line = LineString([start_point, end_point])

        # 在剖面线上生成等间距点
        distances = np.linspace(0, self.profile_line.length, num_points)
        self.profile_points = [self.profile_line.interpolate(distance)
                               for distance in distances]

        print(f"剖面线设置完成: 起点{start_point}, 终点{end_point}")
        print(f"剖面线长度: {self.profile_line.length:.2f} 米")

    def extract_profile_data(self):
        """沿剖面线提取高程和地质数据"""
        if self.profile_line is None:
            print("请先设置剖面线")
            return False

        try:
            profile_data = []
            valid_points = 0

            for point in self.profile_points:
                # 获取点坐标
                x, y = point.x, point.y

                # 提取高程值
                elevation = self.extract_elevation_at_point(x, y)

                # 如果高程值无效，跳过该点
                if np.isnan(elevation):
                    continue

                # 提取地质信息
                geology_info = self.extract_geology_at_point(x, y)

                # 计算沿剖面的距离
                distance = self.profile_line.project(point)

                profile_data.append({
                    'distance': distance,
                    'x': x,
                    'y': y,
                    'elevation': elevation,
                    'geology': geology_info
                })
                valid_points += 1

            self.profile_data = profile_data
            print(f"剖面数据提取完成，有效点数量: {valid_points}/{len(self.profile_points)}")
            return True

        except Exception as e:
            print(f"提取剖面数据时出错: {e}")
            return False

    def extract_elevation_at_point(self, x, y):
        """在指定点提取高程值"""
        try:
            # 使用rasterio的sample方法提取高程值
            # 注意：sample方法需要坐标与数据相同的CRS
            samples = list(self.tin_dataset.sample([(x, y)]))
            if samples:
                elevation = float(samples[0][0])
                # 检查是否为无效值（通常是nodata值）
                if elevation == self.tin_dataset.nodata or elevation < -10000:
                    return np.nan
                return elevation
            else:
                return np.nan

        except Exception as e:
            return np.nan

    def extract_geology_at_point(self, x, y):
        """在指定点提取地质信息"""
        try:
            point = Point(x, y)

            # 查找包含该点的地质多边形
            for idx, row in self.geology_gdf.iterrows():
                if row.geometry.contains(point):
                    geology_type = str(row[self.geology_type_field])
                    return {
                        'geology_type': geology_type,
                        'full_info': dict(row.drop('geometry'))
                    }

            return {"geology_type": "未知", "full_info": {}}

        except Exception as e:
            return {"geology_type": "错误", "full_info": {}}

    def create_geological_profile_plot(self, output_file=None, figsize=(14, 10)):
        """创建地质剖面图"""
        if self.profile_data is None:
            print("请先提取剖面数据")
            return False

        if len(self.profile_data) == 0:
            print("没有有效的剖面数据")
            return False

        try:
            # 准备数据
            distances = [data['distance'] for data in self.profile_data]
            elevations = [data['elevation'] for data in self.profile_data]
            geology_types = [data['geology'].get('geology_type', '未知')
                             for data in self.profile_data]

            # 创建图形
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=figsize,
                                           gridspec_kw={'height_ratios': [3, 1]})

            # 绘制高程剖面
            ax1.plot(distances, elevations, 'k-', linewidth=2, label='地形剖面')
            ax1.fill_between(distances, elevations, min(elevations),
                             alpha=0.3, color='lightblue', label='地形填充')

            ax1.set_ylabel('高程 (m)')
            ax1.set_title('地质剖面图')
            ax1.grid(True, alpha=0.3)
            ax1.legend()

            # 绘制地质单元
            unique_geology = list(set(geology_types))
            colors = plt.cm.Set3(np.linspace(0, 1, len(unique_geology)))
            color_dict = dict(zip(unique_geology, colors))

            # 为每个地质单元创建分段
            current_geology = geology_types[0]
            start_idx = 0

            for i in range(1, len(geology_types)):
                if geology_types[i] != current_geology or i == len(geology_types) - 1:
                    end_idx = i if geology_types[i] != current_geology else i + 1

                    # 绘制地质单元段
                    segment_distances = distances[start_idx:end_idx]
                    segment_elevations = elevations[start_idx:end_idx]

                    # 只为新的地质类型添加图例标签
                    label = current_geology if start_idx == 0 or geology_types[start_idx - 1] != current_geology else ""

                    ax1.fill_between(segment_distances, segment_elevations,
                                     min(elevations), alpha=0.6,
                                     color=color_dict[current_geology],
                                     label=label)

                    # 绘制地质界线
                    if i < len(geology_types) - 1 and geology_types[i] != current_geology:
                        ax1.axvline(x=distances[i], color='red', linestyle='--',
                                    alpha=0.5, linewidth=1)

                    current_geology = geology_types[i]
                    start_idx = i

            # 添加地质图例
            ax1.legend(bbox_to_anchor=(1.05, 1), loc='upper left', title='地质单元')

            # 绘制地质单元条形图
            for i in range(len(unique_geology)):
                geology_mask = [1 if gt == unique_geology[i] else 0
                                for gt in geology_types]
                ax2.fill_between(distances, geology_mask, alpha=0.8,
                                 color=color_dict[unique_geology[i]],
                                 label=unique_geology[i])

            ax2.set_xlabel('沿剖面距离 (m)')
            ax2.set_ylabel('地质单元')
            ax2.set_yticks([])
            ax2.legend(bbox_to_anchor=(1.05, 1), loc='upper left', title='地质单元')

            plt.tight_layout()

            if output_file:
                plt.savefig(output_file, dpi=300, bbox_inches='tight')
                print(f"剖面图已保存至: {output_file}")

            plt.show()
            return True

        except Exception as e:
            print(f"创建剖面图时出错: {e}")
            import traceback
            traceback.print_exc()
            return False


def simple_example():
    """简单示例"""
    # 请修改为你的实际文件路径
    tin_file = r'C:\Users\fanfan\Desktop\新建文件夹 (2)\tin' # 高程数据文件
    geology_shp = r'C:\Users\fanfan\Desktop\新建文件夹\线1.shp'  # 地质图文件

    # 创建地质剖面对象
    profile = GeologicalProfile(tin_file, geology_shp)

    # 加载数据
    if profile.load_tin_data() and profile.load_geology_data():
        # 获取数据范围，帮助设置剖面线
        bounds = profile.tin_dataset.bounds
        print(f"高程数据范围: {bounds}")

        # 设置剖面线（示例：从左到中的一条线）
        # 请根据你的数据范围调整这些坐标
        start_x = bounds.left + (bounds.right - bounds.left) * 0.2
        end_x = bounds.left + (bounds.right - bounds.left) * 0.8
        start_y = bounds.bottom + (bounds.top - bounds.bottom) * 0.5
        end_y = bounds.bottom + (bounds.top - bounds.bottom) * 0.5

        start_point = (50, -277)
        end_point = (856, -1247)

        profile.set_profile_line(start_point, end_point, num_points=500)

        # 提取剖面数据
        if profile.extract_profile_data():
            # 创建并显示剖面图
            profile.create_geological_profile_plot("geological_profile.png")


if __name__ == "__main__":
    simple_example()