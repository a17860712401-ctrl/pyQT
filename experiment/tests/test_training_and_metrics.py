"""训练循环、分类指标和回归指标的单元测试。"""

from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader


SRC_DIR = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC_DIR))

from multispec.data import PairedSpectraDataset
from multispec.metrics import classification_summary, regression_summary
from multispec.models import DualBranchFusionNet, SingleModalNet
from multispec.training import loss_for_task, train_one_epoch


class TestMetrics(unittest.TestCase):
    """用可人工核验的小例子验证评价指标。"""

    def test_perfect_classification_metrics_equal_one(self) -> None:
        labels = np.array([0, 1, 2, 0, 1, 2])
        logits = np.array(
            [
                [8.0, 0.0, 0.0],
                [0.0, 8.0, 0.0],
                [0.0, 0.0, 8.0],
                [7.0, 1.0, 0.0],
                [0.0, 7.0, 1.0],
                [1.0, 0.0, 7.0],
            ]
        )

        result = classification_summary(labels, logits)

        self.assertAlmostEqual(result["accuracy"], 1.0)
        self.assertAlmostEqual(result["balanced_accuracy"], 1.0)
        self.assertAlmostEqual(result["macro_f1"], 1.0)
        self.assertAlmostEqual(result["macro_ovr_roc_auc"], 1.0)

    def test_regression_metrics_match_manual_values(self) -> None:
        targets = np.array([[0.0, 1.0], [2.0, 3.0]])
        predictions = np.array([[1.0, 1.0], [2.0, 5.0]])

        result = regression_summary(targets, predictions)

        self.assertAlmostEqual(result["mae_mean"], 0.75)
        self.assertAlmostEqual(
            result["rmse_mean"],
            (math.sqrt(0.5) + math.sqrt(2.0)) / 2,
        )


class TestTraining(unittest.TestCase):
    """验证分类与回归使用正确损失，并能完成一次 CPU 训练。"""

    def test_loss_types(self) -> None:
        self.assertIsInstance(loss_for_task("classification"), torch.nn.CrossEntropyLoss)
        self.assertIsInstance(loss_for_task("regression"), torch.nn.SmoothL1Loss)

    def test_one_epoch_updates_model_parameters(self) -> None:
        rng = np.random.default_rng(7)
        libs = rng.normal(size=(8, 64)).astype(np.float32)
        raman = rng.normal(size=(8, 48)).astype(np.float32)
        labels = np.array([0, 1] * 4, dtype=np.int64)
        loader = DataLoader(
            PairedSpectraDataset(libs, raman, labels),
            batch_size=4,
            shuffle=False,
        )
        model = DualBranchFusionNet(
            num_outputs=2,
            task="classification",
            embedding_dim=16,
            dropout=0.0,
        )
        optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3)
        before = next(model.parameters()).detach().clone()

        loss = train_one_epoch(model, loader, optimizer, task="classification")
        after = next(model.parameters()).detach()

        self.assertTrue(math.isfinite(loss))
        self.assertGreater(loss, 0.0)
        self.assertFalse(torch.equal(before, after))

    def test_single_modal_input_mode_trains(self) -> None:
        rng = np.random.default_rng(8)
        libs = rng.normal(size=(4, 32)).astype(np.float32)
        raman = rng.normal(size=(4, 24)).astype(np.float32)
        labels = np.array([0, 1, 0, 1], dtype=np.int64)
        loader = DataLoader(
            PairedSpectraDataset(libs, raman, labels),
            batch_size=4,
            shuffle=False,
        )
        model = SingleModalNet(
            modality="raman",
            num_outputs=2,
            embedding_dim=8,
            dropout=0.0,
        )
        optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3)

        loss = train_one_epoch(
            model,
            loader,
            optimizer,
            task="classification",
            input_mode="raman",
        )

        self.assertTrue(math.isfinite(loss))


if __name__ == "__main__":
    unittest.main()
