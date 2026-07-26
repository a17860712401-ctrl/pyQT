"""一维多尺度卷积与双分支融合模型的单元测试。"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import torch


# 直接从源码目录导入，便于在未安装项目包时运行测试。
SRC_DIR = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC_DIR))

from multispec.models import (
    DualBranchFusionNet,
    EarlyFusionNet,
    MultiScaleResidualBlock,
    SingleModalNet,
)


class TestMultiScaleBlock(unittest.TestCase):
    """验证多个卷积核能并行处理同一条一维光谱。"""

    def test_branches_are_concatenated_and_downsampled(self) -> None:
        block = MultiScaleResidualBlock(
            in_channels=12,
            branch_channels=8,
            kernel_sizes=(3, 7, 15),
        )
        output = block(torch.randn(4, 12, 128))

        # 三个分支各输出 8 个通道，池化后长度减半。
        self.assertEqual(tuple(output.shape), (4, 24, 64))

    def test_even_kernel_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            MultiScaleResidualBlock(12, 8, kernel_sizes=(3, 4, 7))


class TestNetworks(unittest.TestCase):
    """验证单模态、直接拼接和双分支模型的输入输出接口。"""

    def test_dual_branch_classification_shape(self) -> None:
        model = DualBranchFusionNet(num_outputs=10, task="classification")
        logits = model(
            torch.randn(5, 1, 256),
            torch.randn(5, 1, 96),
        )

        self.assertEqual(tuple(logits.shape), (5, 10))

    def test_dual_branch_regression_shape(self) -> None:
        model = DualBranchFusionNet(num_outputs=2, task="regression")
        predictions = model(
            torch.randn(3, 1, 256),
            torch.randn(3, 1, 96),
        )

        self.assertEqual(tuple(predictions.shape), (3, 2))

    def test_single_modal_network_shape(self) -> None:
        model = SingleModalNet(modality="raman", num_outputs=10)
        logits = model(torch.randn(2, 1, 96))

        self.assertEqual(tuple(logits.shape), (2, 10))

    def test_early_fusion_accepts_different_axis_lengths(self) -> None:
        model = EarlyFusionNet(num_outputs=10)
        logits = model(
            torch.randn(2, 1, 256),
            torch.randn(2, 1, 96),
        )

        self.assertEqual(tuple(logits.shape), (2, 10))


if __name__ == "__main__":
    unittest.main()
