import geopandas as gpd


def search(gis_file_path):



    try:


        gdf = gpd.read_file(gis_file_path)

        print(f"数据格式: {type(gdf)}")
        print(f"要素数量: {len(gdf)}")
        print(f"坐标系: {gdf.crs}")

        # 显示数据信息
        print("\n数据列:")
        print(gdf.columns.tolist())

        print("\n前33行数据:")
        print(gdf.head(33))



        if hasattr(gdf, 'geometry'):
            print(f"\n几何类型: {gdf.geometry.type.unique()}")

    finally:

        return None


if __name__ == "__main__":

    gis_file = "your_data.shp"  # 或 your_data.geojson, 或 FileGDB路径

    data = search(
        gis_file_path=r'C:\Users\fanfan\Desktop\新建文件夹\线1.shp',

    )


