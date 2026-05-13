
import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
from shapely.geometry import Point, LineString, Polygon
import rasterio
from rasterio.plot import show
import fiona


def read_tin_data(tin_file):
    """
    读取TIN数据
    支持多种格式：Shapefile、GeoJSON、FileGDB等
    """
    try:
        # 尝试作为矢量面读取（TIN通常存储为三角面）
        tin_gdf = gpd.read_file(tin_file)
        print(f"TIN数据读取成功，包含 {len(tin_gdf)} 个三角面")
        return tin_gdf
    except Exception as e:
        print(f"读取TIN数据失败: {e}")
        return None


def read_geology_data(geology_file):
    """
    读取岩性面数据
    """
    try:
        geology_gdf = gpd.read_file(geology_file)
        print(f"岩性数据读取成功，包含 {len(geology_gdf)} 个岩性单元")

        # 检查岩性字段
        print("可用字段:", list(geology_gdf.columns))
        return geology_gdf
    except Exception as e:
        print(f"读取岩性数据失败: {e}")
        return None


# 读取数据
tin_data = read_tin_data(r'C:\Users\fanfan\Desktop\新建文件夹 (2)')  # 替换为你的TIN文件路径
geology_data = read_geology_data(r'C:\Users\fanfan\Desktop\新建文件夹\线1.shp')  # 替换为你的岩性文件路径


# 假设你已经完成了数据读取


# 设置剖面线坐标（替换为你的实际坐标）
profile_coords = [
    (40.500, -267.000),  # 起点

    (993.000, -1411.000)   # 终点
]
