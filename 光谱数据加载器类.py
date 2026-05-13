import pandas as pd
import numpy as np
import matplotlib.pyplot as plt


class SpectralDataLoader:
    """光谱数据加载器"""

    def __init__(self):
        self.wavelengths = None
        self.spectra = None
        self.metadata = None

    def load_excel(self, file_path, wavelength_col=0, sheet_name=0):
        """
        从Excel文件加载光谱数据
        """
        try:
            # 读取Excel文件
            df = pd.read_excel(file_path, sheet_name=sheet_name)

            # 提取波长
            if isinstance(wavelength_col, str):
                self.wavelengths = df[wavelength_col].values
                spectral_df = df.drop(columns=[wavelength_col])
            else:
                self.wavelengths = df.iloc[:, wavelength_col].values
                spectral_df = df.drop(df.columns[wavelength_col], axis=1)

            # 提取光谱数据（转置，使每行是一个样本）
            self.spectra = spectral_df.values.T
            self.column_names = spectral_df.columns.tolist()

            print(f"成功加载数据:")
            print(f"  - 样本数: {self.spectra.shape[0]}")
            print(f"  - 波段数: {self.spectra.shape[1]}")
            print(f"  - 波长范围: {self.wavelengths.min():.1f} - {self.wavelengths.max():.1f} nm")

            return self.wavelengths, self.spectra

        except Exception as e:
            print(f"加载文件时出错: {e}")
            return None, None

    def plot_spectra(self, sample_indices=None, figsize=(12, 6)):
        """
        绘制光谱曲线
        """
        if self.spectra is None:
            print("请先加载数据")
            return

        if sample_indices is None:
            sample_indices = range(min(5, self.spectra.shape[0]))

        plt.figure(figsize=figsize)
        for idx in sample_indices:
            if idx < self.spectra.shape[0]:
                plt.plot(self.wavelengths, self.spectra[idx], label=f'样本 {idx + 1}')

        plt.xlabel('波长 (nm)')
        plt.ylabel('反射率')
        plt.title('光谱曲线')
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.show()

    def get_summary_stats(self):
        """
        获取数据统计摘要
        """
        if self.spectra is None:
            return None

        stats = {
            'n_samples': self.spectra.shape[0],
            'n_bands': self.spectra.shape[1],
            'wavelength_range': (self.wavelengths.min(), self.wavelengths.max()),
            'reflectance_range': (self.spectra.min(), self.spectra.max()),
            'mean_reflectance': np.mean(self.spectra, axis=0),
            'std_reflectance': np.std(self.spectra, axis=0)
        }
        return stats


# 使用示例
if __name__ == "__main__":
    # 创建数据加载器
    loader = SpectralDataLoader()

    # 加载数据
    wavelengths, spectra = loader.load_excel(r"C:\Users\fanfan\Desktop\R.xlsx", wavelength_col=0)

    if wavelengths is not None:
        # 绘制前5个样本的光谱
        loader.plot_spectra(sample_indices=range(5))

        # 获取统计信息
        stats = loader.get_summary_stats()
        print(f"反射率范围: {stats['reflectance_range'][0]:.3f} - {stats['reflectance_range'][1]:.3f}")