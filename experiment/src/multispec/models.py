"""用于 LIBS–Raman 分类和回归的一维卷积网络。"""

from __future__ import annotations

from collections.abc import Sequence

import torch
from torch import nn


def _validate_kernel_sizes(kernel_sizes: Sequence[int]) -> tuple[int, ...]:
    """保证卷积核为正奇数，以便用对称填充保持长度。"""

    kernels = tuple(int(kernel) for kernel in kernel_sizes)
    if not kernels or any(kernel <= 0 or kernel % 2 == 0 for kernel in kernels):
        raise ValueError("kernel_sizes 必须是一个或多个正奇数。")
    return kernels


def _validate_task(task: str) -> str:
    """限制任务类型，减少静默配置错误。"""

    if task not in {"classification", "regression"}:
        raise ValueError("task 只能是 'classification' 或 'regression'。")
    return task


class MultiScaleResidualBlock(nn.Module):
    """用多个不同宽度的卷积核并行提取局部光谱特征。

    每个卷积核都沿同一条一维光谱滑动。
    小卷积核更关注窄峰和峰边缘，大卷积核能同时看到较宽峰、峰群和局部基线。
    各分支在通道维拼接，而不是在物理横坐标上拼接。
    """

    def __init__(
        self,
        in_channels: int,
        branch_channels: int,
        kernel_sizes: Sequence[int] = (3, 7, 15),
    ) -> None:
        super().__init__()
        kernels = _validate_kernel_sizes(kernel_sizes)
        if in_channels <= 0 or branch_channels <= 0:
            raise ValueError("通道数必须为正整数。")

        self.out_channels = branch_channels * len(kernels)
        self.branches = nn.ModuleList(
            [
                nn.Sequential(
                    nn.Conv1d(
                        in_channels,
                        branch_channels,
                        kernel_size=kernel,
                        padding=kernel // 2,
                        bias=False,
                    ),
                    nn.BatchNorm1d(branch_channels),
                    nn.GELU(),
                )
                for kernel in kernels
            ]
        )

        # 1×1 卷积只混合通道，不混合相邻波长点，用于匹配残差通道数。
        self.shortcut = nn.Sequential(
            nn.Conv1d(in_channels, self.out_channels, kernel_size=1, bias=False),
            nn.BatchNorm1d(self.out_channels),
        )
        self.activation = nn.GELU()
        self.pool = nn.MaxPool1d(kernel_size=2)

    def forward(self, values: torch.Tensor) -> torch.Tensor:
        """并行卷积、通道拼接、残差相加，再将序列长度减半。"""

        branch_features = torch.cat(
            [branch(values) for branch in self.branches],
            dim=1,
        )
        fused = self.activation(branch_features + self.shortcut(values))
        return self.pool(fused)


class SpectralEncoder(nn.Module):
    """把任意长度的一维光谱编码为固定长度特征向量。"""

    def __init__(
        self,
        kernel_sizes: Sequence[int],
        embedding_dim: int = 128,
        pooled_bins: int = 8,
        dropout: float = 0.3,
    ) -> None:
        super().__init__()
        _validate_kernel_sizes(kernel_sizes)
        if embedding_dim <= 0 or pooled_bins <= 0:
            raise ValueError("embedding_dim 和 pooled_bins 必须为正整数。")

        self.stem = nn.Sequential(
            nn.Conv1d(1, 32, kernel_size=7, padding=3, bias=False),
            nn.BatchNorm1d(32),
            nn.GELU(),
        )
        self.block1 = MultiScaleResidualBlock(32, 16, kernel_sizes)
        self.block2 = MultiScaleResidualBlock(
            self.block1.out_channels,
            32,
            kernel_sizes,
        )
        self.pool = nn.AdaptiveAvgPool1d(pooled_bins)
        self.projection = nn.Sequential(
            nn.Flatten(),
            nn.Linear(self.block2.out_channels * pooled_bins, embedding_dim),
            nn.LayerNorm(embedding_dim),
            nn.GELU(),
            nn.Dropout(dropout),
        )

    def forward(self, spectrum: torch.Tensor) -> torch.Tensor:
        """输入形状为 ``[批量, 1, 变量数]``。"""

        if spectrum.ndim != 3 or spectrum.shape[1] != 1:
            raise ValueError("光谱输入形状必须为 [B, 1, L]。")
        if spectrum.shape[-1] < 4:
            raise ValueError("光谱长度至少为 4，才能经过两次池化。")

        features = self.stem(spectrum)
        features = self.block1(features)
        features = self.block2(features)
        return self.projection(self.pool(features))


class _PredictionHead(nn.Module):
    """分类和回归共用的全连接预测头。"""

    def __init__(self, in_features: int, num_outputs: int, dropout: float) -> None:
        super().__init__()
        if num_outputs <= 0:
            raise ValueError("num_outputs 必须为正整数。")
        self.layers = nn.Sequential(
            nn.Linear(in_features, 128),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(128, num_outputs),
        )

    def forward(self, features: torch.Tensor) -> torch.Tensor:
        return self.layers(features)


class SingleModalNet(nn.Module):
    """Raman-only 或 LIBS-only 基线网络。"""

    def __init__(
        self,
        modality: str,
        num_outputs: int,
        task: str = "classification",
        embedding_dim: int = 128,
        dropout: float = 0.3,
    ) -> None:
        super().__init__()
        self.task = _validate_task(task)
        if modality not in {"libs", "raman"}:
            raise ValueError("modality 只能是 'libs' 或 'raman'。")

        # LIBS 常有较窄原子发射线；Raman 峰可能更宽，所以使用不同感受野组合。
        kernels = (3, 7, 15) if modality == "libs" else (3, 9, 21)
        self.encoder = SpectralEncoder(kernels, embedding_dim, dropout=dropout)
        self.head = _PredictionHead(embedding_dim, num_outputs, dropout)

    def forward(self, spectrum: torch.Tensor) -> torch.Tensor:
        """返回未经 softmax 的分类 logits 或未经限制的回归值。"""

        return self.head(self.encoder(spectrum))


class EarlyFusionNet(nn.Module):
    """把两条原始一维数组首尾拼接后送入同一编码器的基线。

    LIBS 末点与 Raman 首点在数组中相邻，但物理上并不连续。
    该模型故意保留这种简单做法，用来检验双分支融合是否更合理。
    """

    def __init__(
        self,
        num_outputs: int,
        task: str = "classification",
        embedding_dim: int = 128,
        dropout: float = 0.3,
    ) -> None:
        super().__init__()
        self.task = _validate_task(task)
        self.encoder = SpectralEncoder((3, 7, 15), embedding_dim, dropout=dropout)
        self.head = _PredictionHead(embedding_dim, num_outputs, dropout)

    def forward(self, libs: torch.Tensor, raman: torch.Tensor) -> torch.Tensor:
        """在最后一个数组维度进行首尾拼接。"""

        if libs.ndim != 3 or raman.ndim != 3:
            raise ValueError("LIBS 和 Raman 输入都必须为 [B, 1, L]。")
        if libs.shape[:2] != raman.shape[:2]:
            raise ValueError("两个模态必须具有相同批量大小和通道数。")
        raw_concatenation = torch.cat((libs, raman), dim=-1)
        return self.head(self.encoder(raw_concatenation))


class DualBranchFusionNet(nn.Module):
    """先分别提取 LIBS/Raman 特征，再在特征层融合的主模型。"""

    def __init__(
        self,
        num_outputs: int,
        task: str = "classification",
        embedding_dim: int = 128,
        dropout: float = 0.3,
    ) -> None:
        super().__init__()
        self.task = _validate_task(task)
        self.libs_encoder = SpectralEncoder(
            (3, 7, 15),
            embedding_dim,
            dropout=dropout,
        )
        self.raman_encoder = SpectralEncoder(
            (3, 9, 21),
            embedding_dim,
            dropout=dropout,
        )

        # 两个编码器都输出相同长度向量，可直接在“特征维”拼接。
        fused_dim = embedding_dim * 2
        self.fusion_norm = nn.LayerNorm(fused_dim)
        self.head = _PredictionHead(fused_dim, num_outputs, dropout)

    def encode(
        self,
        libs: torch.Tensor,
        raman: torch.Tensor,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        """返回两个模态各自的特征，便于消融和可解释性分析。"""

        if libs.shape[0] != raman.shape[0]:
            raise ValueError("LIBS 和 Raman 的批量大小必须相同。")
        return self.libs_encoder(libs), self.raman_encoder(raman)

    def forward(self, libs: torch.Tensor, raman: torch.Tensor) -> torch.Tensor:
        """在特征维拼接，不要求两个光谱的横坐标或变量数相同。"""

        libs_features, raman_features = self.encode(libs, raman)
        fused_features = torch.cat((libs_features, raman_features), dim=1)
        return self.head(self.fusion_norm(fused_features))
