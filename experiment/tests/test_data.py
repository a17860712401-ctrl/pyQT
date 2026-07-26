"""数据划分、标准化和配对数据集的单元测试。"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np


# 直接从源码目录导入，避免测试阶段必须先安装本项目。
SRC_DIR = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC_DIR))

from multispec.data import PairedSpectraDataset, assert_group_disjoint
from multispec.preprocessing import ModalityStandardizer


class TestGroupSplit(unittest.TestCase):
    """验证同一独立制备批次不会泄漏到不同数据集合。"""

    def test_disjoint_groups_are_accepted(self) -> None:
        rows = [
            {"prep_batch_id": "B01", "split": "train"},
            {"prep_batch_id": "B01", "split": "train"},
            {"prep_batch_id": "B05", "split": "validation"},
            {"prep_batch_id": "B06", "split": "test"},
        ]

        assert_group_disjoint(rows)

    def test_reused_group_is_rejected(self) -> None:
        rows = [
            {"prep_batch_id": "B01", "split": "train"},
            {"prep_batch_id": "B01", "split": "test"},
        ]

        with self.assertRaisesRegex(ValueError, "B01"):
            assert_group_disjoint(rows)


class TestPreprocessing(unittest.TestCase):
    """验证两个模态分别使用训练集统计量进行标准化。"""

    def test_training_data_are_standardized_per_variable(self) -> None:
        libs_train = np.array([[1.0, 10.0], [3.0, 14.0]], dtype=np.float32)
        raman_train = np.array([[5.0, 2.0], [9.0, 6.0]], dtype=np.float32)

        scaler = ModalityStandardizer().fit(libs_train, raman_train)
        libs_scaled, raman_scaled = scaler.transform(libs_train, raman_train)

        np.testing.assert_allclose(libs_scaled.mean(axis=0), 0.0, atol=1e-6)
        np.testing.assert_allclose(raman_scaled.mean(axis=0), 0.0, atol=1e-6)
        np.testing.assert_allclose(libs_scaled.std(axis=0), 1.0, atol=1e-6)
        np.testing.assert_allclose(raman_scaled.std(axis=0), 1.0, atol=1e-6)

    def test_held_out_data_do_not_change_training_statistics(self) -> None:
        libs_train = np.array([[0.0, 2.0], [2.0, 4.0]], dtype=np.float32)
        raman_train = np.array([[10.0, 20.0], [14.0, 24.0]], dtype=np.float32)
        libs_test = np.array([[100.0, 200.0]], dtype=np.float32)
        raman_test = np.array([[300.0, 400.0]], dtype=np.float32)

        scaler = ModalityStandardizer().fit(libs_train, raman_train)
        scaler.transform(libs_test, raman_test)

        np.testing.assert_allclose(scaler.libs_mean, [1.0, 3.0])
        np.testing.assert_allclose(scaler.raman_mean, [12.0, 22.0])


class TestPairedDataset(unittest.TestCase):
    """验证配对样本的两个模态和标签保持对齐。"""

    @unittest.skipUnless(
        __import__("importlib").util.find_spec("torch") is not None,
        "本机尚未安装 PyTorch",
    )
    def test_dataset_adds_channel_dimension(self) -> None:
        libs = np.arange(12, dtype=np.float32).reshape(3, 4)
        raman = np.arange(15, dtype=np.float32).reshape(3, 5)
        targets = np.array([0, 1, 2], dtype=np.int64)

        dataset = PairedSpectraDataset(libs, raman, targets)
        libs_item, raman_item, target = dataset[1]

        self.assertEqual(tuple(libs_item.shape), (1, 4))
        self.assertEqual(tuple(raman_item.shape), (1, 5))
        self.assertEqual(int(target), 1)

    def test_mismatched_sample_counts_are_rejected(self) -> None:
        libs = np.zeros((3, 4), dtype=np.float32)
        raman = np.zeros((2, 5), dtype=np.float32)
        targets = np.zeros(3, dtype=np.int64)

        with self.assertRaises(ValueError):
            PairedSpectraDataset(libs, raman, targets)


if __name__ == "__main__":
    unittest.main()
