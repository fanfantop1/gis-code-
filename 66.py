import numpy as np
import matplotlib.pyplot as plt
from osgeo import gdal, ogr
import geopandas as gpd
from shapely.geometry import LineString, Point
import rasterio
from rasterio.plot import show
import fiona


class GeologicalProfile:
    def __init__(self, tin_file, geology_shp_file):
        """
        初始化地质剖面类

        Parameters:
        tin_file: TIN高程数据文件路径
        geology_shp_file: 地质图SHP文件路径
        """
        self.tin_file = tin_file
        self.geology_file = geology_shp_file
        self.profile_line = None
        self.profile_data = None

    def load_tin_data(self):
        """加载TIN高程数据"""
        try:
            self.tin_dataset = gdal.Open(self.tin_file)
            if self.tin_dataset is None:
                raise Exception(f"无法打开TIN文件: {self.tin_file}")

            # 获取地理变换参数
            self.geotransform = self.tin_dataset.GetGeoTransform()

            # 读取高程数据
            self.elevation_band = self.tin_dataset.GetRasterBand(1)
            self.elevation_data = self.elevation_band.ReadAsArray()

            print("TIN数据加载成功")
            return True

        except Exception as e:
            print(f"加载TIN数据时出错: {e}")
            return False

    def load_geology_data(self):
        """加载地质数据"""
        try:
            self.geology_gdf = gpd.read_file(self.geology_file)
            print("地质数据加载成功")
            print(f"地质单元类型: {self.geology_gdf.columns.tolist()}")
            return True

        except Exception as e:
            print(f"加载地质数据时出错: {e}")
            return False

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
        self.profile_points = [self.profile_line.interpolate(distance) for distance in distances]

        print(f"剖面线设置完成: 起点{start_point}, 终点{end_point}")

    def extract_profile_data(self):
        """沿剖面线提取高程和地质数据"""
        if self.profile_line is None:
            print("请先设置剖面线")
            return False

        try:
            profile_data = []

            for point in self.profile_points:
                # 获取点坐标
                x, y = point.x, point.y

                # 提取高程值
                elevation = self.extract_elevation_at_point(x, y)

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

            self.profile_data = profile_data
            print("剖面数据提取完成")
            return True

        except Exception as e:
            print(f"提取剖面数据时出错: {e}")
            return False

    def extract_elevation_at_point(self, x, y):
        """在指定点提取高程值"""
        try:
            # 将地理坐标转换为像素坐标
            px = int((x - self.geotransform[0]) / self.geotransform[1])
            py = int((y - self.geotransform[3]) / self.geotransform[5])

            # 检查坐标是否在有效范围内
            if (0 <= px < self.elevation_data.shape[1] and
                    0 <= py < self.elevation_data.shape[0]):
                return self.elevation_data[py, px]
            else:
                return np.nan

        except Exception as e:
            print(f"提取高程值时出错: {e}")
            return np.nan

    def extract_geology_at_point(self, x, y):
        """在指定点提取地质信息"""
        try:
            point = Point(x, y)

            # 查找包含该点的地质多边形
            for idx, row in self.geology_gdf.iterrows():
                if row.geometry.contains(point):
                    # 返回地质信息（这里假设有一个'geology_type'字段）
                    # 你可以根据实际的地质图字段名进行调整
                    geology_info = {}
                    for col in self.geology_gdf.columns:
                        if col != 'geometry':
                            geology_info[col] = row[col]
                    return geology_info

            return {"geology_type": "未知"}

        except Exception as e:
            print(f"提取地质信息时出错: {e}")
            return {"geology_type": "错误"}

    def create_geological_profile_plot(self, output_file=None, figsize=(12, 8)):
        """创建地质剖面图"""
        if self.profile_data is None:
            print("请先提取剖面数据")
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
                             alpha=0.3, color='gray')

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
                    # 绘制地质单元段
                    segment_distances = distances[start_idx:i]
                    segment_elevations = elevations[start_idx:i]

                    ax1.fill_between(segment_distances, segment_elevations,
                                     min(elevations), alpha=0.6,
                                     color=color_dict[current_geology],
                                     label=current_geology if current_geology not in
                                                              [l.get_text() for l in
                                                               ax1.get_legend().get_lines()] else "")

                    current_geology = geology_types[i]
                    start_idx = i

            # 添加地质图例
            ax1.legend(bbox_to_anchor=(1.05, 1), loc='upper left')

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
            ax2.legend(bbox_to_anchor=(1.05, 1), loc='upper left')

            plt.tight_layout()

            if output_file:
                plt.savefig(output_file, dpi=300, bbox_inches='tight')
                print(f"剖面图已保存至: {output_file}")

            plt.show()
            return True

        except Exception as e:
            print(f"创建剖面图时出错: {e}")
            return False

    def create_detailed_geological_profile(self, output_file=None, figsize=(15, 10)):
        """创建更详细的地质剖面图"""
        if self.profile_data is None:
            print("请先提取剖面数据")
            return False

        try:
            fig, ax = plt.subplots(figsize=figsize)

            distances = [data['distance'] for data in self.profile_data]
            elevations = [data['elevation'] for data in self.profile_data]
            geology_types = [data['geology'].get('geology_type', '未知')
                             for data in self.profile_data]

            # 创建地质单元颜色映射
            unique_geology = sorted(list(set(geology_types)))
            colors = plt.cm.tab20(np.linspace(0, 1, len(unique_geology)))
            color_dict = dict(zip(unique_geology, colors))

            # 绘制地质剖面
            current_geology = geology_types[0]
            start_idx = 0

            for i in range(1, len(geology_types)):
                if geology_types[i] != current_geology or i == len(geology_types) - 1:
                    end_idx = i if i == len(geology_types) - 1 else i

                    segment_distances = distances[start_idx:end_idx]
                    segment_elevations = elevations[start_idx:end_idx]

                    ax.fill_between(segment_distances, segment_elevations,
                                    min(elevations), alpha=0.7,
                                    color=color_dict[current_geology],
                                    label=current_geology)

                    # 绘制地质界线
                    if i < len(geology_types) - 1:
                        ax.axvline(x=distances[i], color='red', linestyle='--',
                                   alpha=0.7, linewidth=1)

                    current_geology = geology_types[i]
                    start_idx = i

            # 绘制地形线
            ax.plot(distances, elevations, 'k-', linewidth=1.5, label='地形线')

            ax.set_xlabel('沿剖面距离 (m)')
            ax.set_ylabel('高程 (m)')
            ax.set_title('详细地质剖面图')
            ax.grid(True, alpha=0.3)
            ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left')

            plt.tight_layout()

            if output_file:
                plt.savefig(output_file, dpi=300, bbox_inches='tight')
                print(f"详细剖面图已保存至: {output_file}")

            plt.show()
            return True

        except Exception as e:
            print(f"创建详细剖面图时出错: {e}")
            return False


def main():
    # 示例用法
    tin_file = r'C:\Users\fanfan\Desktop\新建文件夹 (2)'  # 替换为你的TIN文件路径
    geology_shp = r'C:\Users\fanfan\Desktop\新建文件夹\线1.shp'  # 替换为你的地质图SHP文件路径

    # 创建地质剖面对象
    profile = GeologicalProfile(tin_file, geology_shp)

    # 加载数据
    if profile.load_tin_data() and profile.load_geology_data():
        # 设置剖面线（需要根据你的数据范围调整起点和终点）
        start_point = (50, -277)  # 替换为实际起点坐标
        end_point = (856, -1247)  # 替换为实际终点坐标

        profile.set_profile_line(start_point, end_point, num_points=1000)

        # 提取剖面数据
        if profile.extract_profile_data():
            # 创建并显示剖面图
            profile.create_geological_profile_plot("geological_profile.png")
            profile.create_detailed_geological_profile("detailed_geological_profile.png")


if __name__ == "__main__":
    main()