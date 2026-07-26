"""合成 LIBS–Raman 数据生成器的单元测试。"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np


SRC_DIR = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC_DIR))

from multispec.synthetic import make_classification_data, make_regression_data


class TestSyntheticClassification(unittest.TestCase):
    """验证分类数据的形状、批次标识和随机种子。"""

    def test_shapes_follow_requested_design(self) -> None:
        data = make_classification_data(
            num_classes=4,
            batches_per_class=6,
            samples_per_batch=3,
            libs_length=64,
            raman_length=48,
            seed=11,
        )

        self.assertEqual(data.libs.shape, (72, 64))
        self.assertEqual(data.raman.shape, (72, 48))
        self.assertEqual(data.targets.shape, (72,))
        self.assertEqual(data.group_ids.shape, (72,))
        self.assertEqual(len(np.unique(data.targets)), 4)
        self.assertEqual(len(np.unique(data.group_ids)), 24)

    def test_same_seed_reproduces_data(self) -> None:
        first = make_classification_data(
            num_classes=3,
            batches_per_class=2,
            samples_per_batch=2,
            libs_length=32,
            raman_length=24,
            seed=5,
        )
        second = make_classification_data(
            num_classes=3,
            batches_per_class=2,
            samples_per_batch=2,
            libs_length=32,
            raman_length=24,
            seed=5,
        )

        np.testing.assert_array_equal(first.libs, second.libs)
        np.testing.assert_array_equal(first.raman, second.raman)


class TestSyntheticRegression(unittest.TestCase):
    """验证双组分浓度回归数据接口。"""

    def test_regression_targets_have_two_concentrations(self) -> None:
        data = make_regression_data(
            concentration_grid=(0.0, 0.1, 0.2),
            batches_per_formulation=3,
            samples_per_batch=2,
            libs_length=64,
            raman_length=48,
            seed=9,
        )

        # 3×3 个配方，每个配方 3 批，每批 2 个样本。
        self.assertEqual(data.libs.shape, (54, 64))
        self.assertEqual(data.raman.shape, (54, 48))
        self.assertEqual(data.targets.shape, (54, 2))
        self.assertGreaterEqual(float(data.targets.min()), 0.0)
        self.assertLessEqual(float(data.targets.max()), 0.200001)


if __name__ == "__main__":
    unittest.main()
