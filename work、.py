

# -*- coding: utf-8 -*-
"""
地质剖面分析系统 - 完整代码
功能：从TIN高程数据和岩性面数据生成地质剖面图
作者：DeepSeek
日期：2024年
"""

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from shapely.geometry import Point, LineString, Polygon
import matplotlib.patches as patches
from matplotlib.colors import ListedColormap
import os
import sys


class GeologicalProfile:
    """地质剖面分析类"""

    def __init__(self):
        self.tin_data = None
        self.geology_data = None
        self.profile_line = None
        self.distances = None
        self.elevations = None
        self.boundaries = None

    def load_tin_data(self, tin_file):
        """
        加载TIN数据
        支持Shapefile、GeoJSON等格式
        """
        try:
            self.tin_data = gpd.read_file(tin_file)
            print(f"✓ TIN数据加载成功: {len(self.tin_data)} 个三角面")

            # 检查高程字段
            elev_fields = [f for f in self.tin_data.columns if
                           any(word in f.lower() for word in ['elev', 'z', 'height', 'dem'])]
            if elev_fields:
                print(f"  发现高程字段: {elev_fields}")
            else:
                print("  警告: 未发现明确的高程字段")

            return True
        except Exception as e:
            print(f"✗ TIN数据加载失败: {e}")
            return False

    def load_geology_data(self, geology_file):
        """
        加载岩性面数据
        """
        try:
            self.geology_data = gpd.read_file(geology_file)
            print(f"✓ 岩性数据加载成功: {len(self.geology_data)} 个岩性单元")

            # 检查岩性字段
            geology_fields = [f for f in self.geology_data.columns if any(word in f.lower() for word in
                                                                          ['rock', 'lith', 'geol', 'type', '岩性',
                                                                           '地层'])]
            if geology_fields:
                print(f"  发现岩性字段: {geology_fields}")
            else:
                print("  警告: 未发现明确的岩性字段，将使用默认值")

            return True
        except Exception as e:
            print(f"✗ 岩性数据加载失败: {e}")
            return False

    def set_profile_line(self, start_point, end_point):
        """
        设置剖面线
        参数: start_point, end_point - 格式: (x, y)
        """
        self.profile_line = LineString([start_point, end_point])
        print(f"✓ 剖面线设置: {start_point} -> {end_point}")
        print(f"  剖面线长度: {self.profile_line.length:.2f} 米")
        return True

    def set_profile_line_from_coords(self, coords):
        """
        从坐标列表设置剖面线
        参数: coords - [(x1,y1), (x2,y2), ...]
        """
        if len(coords) < 2:
            print("✗ 需要至少两个点来定义剖面线")
            return False

        self.profile_line = LineString(coords)
        print(f"✓ 剖面线设置: {len(coords)} 个点")
        print(f"  剖面线长度: {self.profile_line.length:.2f} 米")
        return True

    def extract_elevation_from_tin(self, sampling_interval=None):
        """
        从TIN数据提取剖面线高程
        """
        if self.tin_data is None or self.profile_line is None:
            print("✗ 需要先加载TIN数据和设置剖面线")
            return False

        print("正在提取高程数据...")

        # 确定采样间隔
        if sampling_interval is None:
            sampling_interval = self.profile_line.length / 500  # 默认采样500个点

        distances = []
        elevations = []

        # 沿剖面线采样
        current_distance = 0
        while current_distance <= self.profile_line.length:
            point = self.profile_line.interpolate(current_distance)

            # 查找包含该点的三角面
            elevation = self._find_point_elevation(point)
            if elevation is not None:
                distances.append(current_distance)
                elevations.append(elevation)

            current_distance += sampling_interval

        self.distances = np.array(distances)
        self.elevations = np.array(elevations)

        print(f"✓ 高程提取完成: {len(self.distances)} 个采样点")
        print(f"  高程范围: {np.min(self.elevations):.2f} - {np.max(self.elevations):.2f} 米")

        return True

    def _find_point_elevation(self, point):
        """
        在TIN数据中查找点的高程
        """
        # 方法1: 查找包含该点的三角面
        for idx, tin_face in self.tin_data.iterrows():
            if tin_face.geometry.contains(point) or tin_face.geometry.intersects(point):
                return self._extract_elevation_from_tin_face(tin_face, point)

        # 方法2: 查找最近的三角面
        if len(self.distances) > 0:
            # 使用最近点的高程进行插值
            return np.interp(point.x, [p.x for p in self._get_tin_points()],
                             [p.z for p in self._get_tin_points() if hasattr(p, 'z')])

        return None

    def _extract_elevation_from_tin_face(self, tin_face, point):
        """
        从三角面提取点的高程
        """
        # 尝试不同的高程字段
        elev_fields = [f for f in tin_face.index if any(word in f.lower() for word in ['elev', 'z', 'height'])]

        for field in elev_fields:
            if pd.notna(tin_face[field]):
                return float(tin_face[field])

        # 如果三角面有Z坐标，使用顶点平均高程
        try:
            if hasattr(tin_face.geometry, 'exterior'):
                coords = list(tin_face.geometry.exterior.coords)
                if len(coords) > 0 and len(coords[0]) > 2:
                    z_values = [coord[2] for coord in coords]
                    return np.mean(z_values)
        except:
            pass

        # 最后尝试使用几何中心的坐标
        try:
            centroid = tin_face.geometry.centroid
            if hasattr(centroid, 'z') and centroid.z != 0:
                return centroid.z
        except:
            pass

        return None

    def _get_tin_points(self):
        """
        获取TIN的所有顶点（用于插值）
        """
        points = []
        for idx, tin_face in self.tin_data.iterrows():
            if hasattr(tin_face.geometry, 'exterior'):
                coords = list(tin_face.geometry.exterior.coords)
                for coord in coords:
                    if len(coord) > 2:
                        points.append(Point(coord[0], coord[1], coord[2]))
        return points

    def extract_geology_boundaries(self):
        """
        提取沿剖面线的岩性界线
        """
        if self.geology_data is None or self.profile_line is None:
            print("✗ 需要先加载岩性数据和设置剖面线")
            return False

        print("正在提取岩性界线...")

        boundaries = []

        # 确定岩性字段
        geology_field = self._identify_geology_field()

        # 查找与剖面线相交的岩性单元
        for idx, geology_unit in self.geology_data.iterrows():
            if self.profile_line.intersects(geology_unit.geometry):
                intersection = self.profile_line.intersection(geology_unit.geometry)
                rock_type = geology_unit[geology_field] if pd.notna(geology_unit[geology_field]) else f"岩性_{idx}"

                self._process_intersection(intersection, rock_type, boundaries)

        # 按距离排序并去重
        if boundaries:
            # 按距离排序
            boundaries.sort(key=lambda x: x['distance'])

            # 简单的去重（距离相近的点合并）
            unique_boundaries = []
            last_distance = -10  # 初始值，确保第一个点被添加
            min_distance = self.profile_line.length * 0.01  # 最小间距为剖面线长度的1%

            for boundary in boundaries:
                if abs(boundary['distance'] - last_distance) > min_distance:
                    unique_boundaries.append(boundary)
                    last_distance = boundary['distance']

            self.boundaries = unique_boundaries
            print(f"✓ 岩性界线提取完成: {len(self.boundaries)} 个界线点")
        else:
            self.boundaries = []
            print("⚠ 未发现岩性界线")

        return True

    def _identify_geology_field(self):
        """识别岩性字段"""
        geology_fields = [f for f in self.geology_data.columns if any(word in f.lower() for word in
                                                                      ['rock', 'lith', 'geol', 'type', '岩性', '地层'])]
        if geology_fields:
            return geology_fields[0]
        else:
            # 如果没有明确的岩性字段，使用第一个文本字段
            text_fields = [f for f in self.geology_data.columns if self.geology_data[f].dtype == 'object']
            if text_fields:
                return text_fields[0]
            else:
                # 最后使用索引
                self.geology_data['rock_type'] = [f'岩性_{i}' for i in range(len(self.geology_data))]
                return 'rock_type'

    def _process_intersection(self, intersection, rock_type, boundaries):
        """处理几何相交"""
        if intersection.is_empty:
            return

        if intersection.geom_type == 'MultiLineString':
            for line in intersection.geoms:
                self._add_line_boundaries(line, rock_type, boundaries)
        elif intersection.geom_type == 'LineString':
            self._add_line_boundaries(intersection, rock_type, boundaries)
        elif intersection.geom_type == 'MultiPoint':
            for point in intersection.geoms:
                self._add_point_boundary(point, rock_type, boundaries)
        elif intersection.geom_type == 'Point':
            self._add_point_boundary(intersection, rock_type, boundaries)

    def _add_line_boundaries(self, line, rock_type, boundaries):
        """添加线相交的边界"""
        start_point = Point(line.coords[0])
        end_point = Point(line.coords[-1])

        start_distance = self.profile_line.project(start_point)
        end_distance = self.profile_line.project(end_point)

        boundaries.append({
            'distance': start_distance,
            'rock_type': f"{rock_type}_开始",
            'geometry': start_point,
            'type': 'start'
        })

        boundaries.append({
            'distance': end_distance,
            'rock_type': f"{rock_type}_结束",
            'geometry': end_point,
            'type': 'end'
        })

    def _add_point_boundary(self, point, rock_type, boundaries):
        """添加点相交的边界"""
        distance = self.profile_line.project(point)
        boundaries.append({
            'distance': distance,
            'rock_type': rock_type,
            'geometry': point,
            'type': 'boundary'
        })

    def create_geological_profile(self, title="地质剖面图", save_path=None):
        """
        创建完整的地质剖面图
        """
        if self.distances is None or len(self.distances) == 0:
            print("✗ 没有高程数据，请先执行高程提取")
            return False

        print("正在生成地质剖面图...")

        # 创建图表
        fig = plt.figure(figsize=(14, 10))

        # 上部：地形剖面
        ax1 = plt.subplot2grid((3, 1), (0, 0), rowspan=2)

        # 绘制地形剖面
        ax1.plot(self.distances, self.elevations, 'k-', linewidth=2, label='地形剖面')
        ax1.fill_between(self.distances, self.elevations, np.min(self.elevations),
                         alpha=0.3, color='lightblue', label='地形')

        # 添加岩性界线
        if self.boundaries:
            self._add_boundaries_to_plot(ax1)

        # 设置图表属性
        ax1.set_xlabel('沿剖面线距离 (m)')
        ax1.set_ylabel('高程 (m)')
        ax1.set_title(f'{title} - 地形剖面')
        ax1.grid(True, alpha=0.3)
        ax1.legend(loc='upper right')

        # 下部：岩性柱状图
        ax2 = plt.subplot2grid((3, 1), (2, 0))
        self._create_lithology_column(ax2)

        plt.tight_layout()

        # 保存图表
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"✓ 剖面图已保存: {save_path}")

        plt.show()
        return True

    def _add_boundaries_to_plot(self, ax):
        """在剖面图上添加岩性界线"""
        colors = plt.cm.Set3(np.linspace(0, 1, len(self.boundaries)))

        for i, boundary in enumerate(self.boundaries):
            # 在剖面线上找到对应高程
            idx = np.argmin(np.abs(self.distances - boundary['distance']))
            elevation_at_boundary = self.elevations[idx]

            # 绘制垂直参考线
            ax.axvline(x=boundary['distance'], color='red',
                       linestyle='--', alpha=0.7, linewidth=1)

            # 添加标记点
            ax.plot(boundary['distance'], elevation_at_boundary, 'ro',
                    markersize=6, markeredgecolor='darkred', label='岩性界线' if i == 0 else "")

            # 添加岩性标注（避免重叠）
            text_y = elevation_at_boundary + (np.max(self.elevations) - np.min(self.elevations)) * 0.05
            ax.text(boundary['distance'], text_y, boundary['rock_type'],
                    rotation=45, ha='left', va='bottom', fontsize=9,
                    bbox=dict(boxstyle="round,pad=0.2", fc="yellow", alpha=0.7))

    def _create_lithology_column(self, ax):
        """创建岩性柱状图"""
        if not self.boundaries:
            ax.text(0.5, 0.5, '无岩性界线数据', ha='center', va='center',
                    transform=ax.transAxes, fontsize=12)
            ax.set_title('岩性柱状图 (无数据)')
            return

        # 创建简化的岩性序列
        lithology_sequence = self._create_lithology_sequence()

        # 绘制岩性柱
        y_bottom = 0
        bar_height = 1

        for i, (start_dist, end_dist, rock_type) in enumerate(lithology_sequence):
            width = end_dist - start_dist
            color = self._get_rock_color(rock_type)

            # 绘制岩性矩形
            rect = patches.Rectangle((start_dist, y_bottom), width, bar_height,
                                     facecolor=color, edgecolor='black', alpha=0.8)
            ax.add_patch(rect)

            # 添加岩性标注（只在足够宽的区域添加）
            if width > self.profile_line.length * 0.05:  # 宽度大于剖面线长度的5%
                ax.text(start_dist + width / 2, y_bottom + bar_height / 2, rock_type,
                        ha='center', va='center', fontsize=8, rotation=0,
                        bbox=dict(boxstyle="round,pad=0.1", fc="white", alpha=0.7))

        ax.set_xlim(0, self.profile_line.length)
        ax.set_ylim(y_bottom, y_bottom + bar_height)
        ax.set_xlabel('沿剖面线距离 (m)')
        ax.set_ylabel('')
        ax.set_title('岩性柱状图')
        ax.set_yticks([])
        ax.grid(True, axis='x', alpha=0.3)

    def _create_lithology_sequence(self):
        """创建岩性序列"""
        sequence = []

        # 如果没有界线，创建默认序列
        if not self.boundaries:
            sequence.append((0, self.profile_line.length, "未知岩性"))
            return sequence

        #