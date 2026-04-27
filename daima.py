import pandas as pd
import numpy as np
import xgboost as xgb
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import accuracy_score, cohen_kappa_score
from sklearn.datasets import make_classification


class MachineLearningTrainer:
    def __init__(self):
        # 初始化存储容器，用于保存训练好的模型、缩放器等状态
        self.models = {}
        self.scalers = {}
        self.class_labels = None
        self.selected_features = None
        self.feature_importance_df = None
        self.xgb_label_encoder = None

    def train_models(self, train_data, models_config, selected_features):
        """训练机器学习模型"""
        try:
            # 数据清洗：去除包含空值的行
            train_data = train_data.dropna(subset=selected_features + ['class_id'])

            # 准备训练数据
            X = train_data[selected_features]
            y = train_data['class_id']

            # 划分训练测试集，stratify=y 确保类别比例平衡
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.3, random_state=42, stratify=y
            )

            # 保存类别标签
            self.class_labels = {i: label for i, label in enumerate(np.unique(y))}
            self.selected_features = selected_features
            results = {}

            # ================= 训练随机森林 =================
            if models_config.get('rf', False):
                print(">>> 训练随机森林模型...")
                rf_model = RandomForestClassifier(
                    n_estimators=models_config.get('rf_ntree', 500),
                    random_state=42,
                    n_jobs=-1
                )
                rf_model.fit(X_train, y_train)
                self.models['rf'] = rf_model

                # 计算特征重要性
                self.feature_importance_df = pd.DataFrame({
                    'Feature': selected_features,
                    'Importance': rf_model.feature_importances_
                }).sort_values('Importance', ascending=False)

                # 评估模型
                y_pred = rf_model.predict(X_test)
                accuracy = accuracy_score(y_test, y_pred)
                kappa = cohen_kappa_score(y_test, y_pred)
                results['Random Forest'] = {'accuracy': accuracy, 'kappa': kappa}
                print(f"随机森林准确率: {accuracy:.4f}")

            # ================= 训练SVM =================
            if models_config.get('svm', False):
                print(">>> 训练SVM模型...")
                svm_model = SVC(
                    C=models_config.get('svm_cost', 1.0),
                    kernel='rbf',
                    probability=True,
                    random_state=42
                )
                svm_model.fit(X_train, y_train)
                self.models['svm'] = svm_model

                # 评估模型
                y_pred = svm_model.predict(X_test)
                accuracy = accuracy_score(y_test, y_pred)
                kappa = cohen_kappa_score(y_test, y_pred)
                results['SVM'] = {'accuracy': accuracy, 'kappa': kappa}
                print(f"SVM准确率: {accuracy:.4f}")

            # ================= 训练BP神经网络 =================
            if models_config.get('bp', False):
                print(">>> 训练BP神经网络模型...")
                # 神经网络对数据尺度敏感，必须进行标准化
                scaler = StandardScaler()
                X_train_scaled = scaler.fit_transform(X_train)
                X_test_scaled = scaler.transform(X_test)
                self.scalers['bp'] = scaler

                bp_model = MLPClassifier(
                    hidden_layer_sizes=(models_config.get('bp_size', 10),),
                    max_iter=1000,
                    random_state=42,
                    early_stopping=True
                )
                bp_model.fit(X_train_scaled, y_train)
                self.models['bp'] = bp_model

                # 评估模型
                y_pred = bp_model.predict(X_test_scaled)
                accuracy = accuracy_score(y_test, y_pred)
                kappa = cohen_kappa_score(y_test, y_pred)
                results['BP Neural Network'] = {'accuracy': accuracy, 'kappa': kappa}
                print(f"BP神经网络准确率: {accuracy:.4f}")

            # ================= 训练XGBoost =================
            if models_config.get('xgb', False):
                print(">>> 训练XGBoost模型...")
                # XGBoost要求标签必须从0开始连续编码
                le = LabelEncoder()
                y_train_xgb = le.fit_transform(y_train)
                y_test_xgb = le.transform(y_test)

                xgb_model = xgb.XGBClassifier(
                    n_estimators=models_config.get('xgb_rounds', 100),
                    random_state=42,
                    n_jobs=-1,
                    eval_metric='mlogloss'
                )
                xgb_model.fit(X_train, y_train_xgb)
                self.models['xgb'] = xgb_model
                self.xgb_label_encoder = le  # 保存编码器用于后续预测时解码

                # 评估模型
                y_pred = xgb_model.predict(X_test)
                accuracy = accuracy_score(y_test_xgb, y_pred)
                kappa = cohen_kappa_score(y_test_xgb, y_pred)
                results['XGBoost'] = {'accuracy': accuracy, 'kappa': kappa}
                print(f"XGBoost准确率: {accuracy:.4f}")

            return results

        except Exception as e:
            raise Exception(f"模型训练失败: {str(e)}")


# ================= =================
if __name__ == "__main__":

    file_path = "your_data.csv"

    # 根据你的文件类型选择读取方式：
    # 如果是 CSV 文件：
    df = pd.read_csv(file_path)

    # 如果是 Excel 文件 (需要先运行 pip install openpyxl)：
    # df = pd.read_excel("your_data.xlsx")

    print(f"数据加载成功！共有 {len(df)} 行数据。")

    # df = df.rename(columns={'你的原始标签列名': 'class_id'})

    # 表格中存在的列名
    features_to_use = ['']

    # 配置要训练的模型及超参数
    config = {
        'rf': True, 'rf_ntree': 100,
        'svm': True, 'svm_cost': 1.0,
        'bp': True, 'bp_size': 50,
        'xgb': True, 'xgb_rounds': 100
    }

    print("\n2. 初始化训练器并开始训练...")
    trainer = MachineLearningTrainer()

    # 执行训练
    training_results = trainer.train_models(
        train_data=df,
        models_config=config,
        selected_features=features_to_use
    )

    print("\n3. 训练最终结果汇总:")
    for model_name, metrics in training_results.items():
        print(f"{model_name:<20} Accuracy: {metrics['accuracy']:.4f} | Kappa: {metrics['kappa']:.4f}")