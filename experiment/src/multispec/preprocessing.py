"""LIBS 与 Raman 分模态预处理工具。"""

from __future__ import annotations

import numpy as np


class ModalityStandardizer:
    """按变量分别标准化两个模态，并且只从训练集学习参数。"""

    def __init__(self, eps: float = 1e-8) -> None:
        self.eps = float(eps)
        self.libs_mean: np.ndarray | None = None
        self.libs_std: np.ndarray | None = None
        self.raman_mean: np.ndarray | None = None
        self.raman_std: np.ndarray | None = None

    @staticmethod
    def _validate(name: str, values: np.ndarray) -> np.ndarray:
        array = np.asarray(values, dtype=np.float32)
        if array.ndim != 2:
            raise ValueError(f"{name} 必须是二维数组 [N, L]。")
        if not np.isfinite(array).all():
            raise ValueError(f"{name} 包含 NaN 或无穷值。")
        return array

    def fit(
        self,
        libs_train: np.ndarray,
        raman_train: np.ndarray,
    ) -> "ModalityStandardizer":
        """仅使用训练集估计逐变量均值和标准差。"""

        libs = self._validate("libs_train", libs_train)
        raman = self._validate("raman_train", raman_train)

        self.libs_mean = libs.mean(axis=0)
        self.libs_std = np.maximum(libs.std(axis=0), self.eps)
        self.raman_mean = raman.mean(axis=0)
        self.raman_std = np.maximum(raman.std(axis=0), self.eps)
        return self

    def transform(
        self,
        libs: np.ndarray,
        raman: np.ndarray,
    ) -> tuple[np.ndarray, np.ndarray]:
        """用已经拟合的训练集参数变换任意数据集合。"""

        if any(
            value is None
            for value in (
                self.libs_mean,
                self.libs_std,
                self.raman_mean,
                self.raman_std,
            )
        ):
            raise RuntimeError("必须先对训练集调用 fit，再调用 transform。")

        libs_array = self._validate("libs", libs)
        raman_array = self._validate("raman", raman)
        if libs_array.shape[1] != len(self.libs_mean):
            raise ValueError("LIBS 变量数与训练集不一致。")
        if raman_array.shape[1] != len(self.raman_mean):
            raise ValueError("Raman 变量数与训练集不一致。")

        libs_scaled = (libs_array - self.libs_mean) / self.libs_std
        raman_scaled = (raman_array - self.raman_mean) / self.raman_std
        return libs_scaled.astype(np.float32), raman_scaled.astype(np.float32)

    def fit_transform(
        self,
        libs_train: np.ndarray,
        raman_train: np.ndarray,
    ) -> tuple[np.ndarray, np.ndarray]:
        """拟合训练集并立即返回标准化后的训练数据。"""

        return self.fit(libs_train, raman_train).transform(libs_train, raman_train)
