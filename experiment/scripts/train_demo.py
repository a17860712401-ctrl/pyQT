"""运行 LIBS-only、Raman-only、直接拼接和双分支融合的合成数据演示。

示例：
    ..\experiment\.venv\Scripts\python.exe experiment\scripts\train_demo.py --quick

合成数据只用于确认代码链路可运行，输出不能作为真实实验结论。
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path
from typing import Any

import numpy as np
import torch
from torch.utils.data import DataLoader


PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR / "src"))

from multispec.data import PairedSpectraDataset
from multispec.metrics import classification_summary, regression_summary
from multispec.models import DualBranchFusionNet, EarlyFusionNet, SingleModalNet
from multispec.preprocessing import ModalityStandardizer
from multispec.synthetic import (
    SyntheticSpectra,
    make_classification_data,
    make_regression_data,
)
from multispec.training import predict, train_one_epoch


def set_seed(seed: int) -> None:
    """固定主要随机源，便于重复演示结果。"""

    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def batch_number(group_id: str) -> int:
    """从 ``C00_B06`` 或 ``F00_B03`` 中读取批次编号。"""

    return int(group_id.rsplit("_B", maxsplit=1)[1])


def prepare_splits(
    data: SyntheticSpectra,
    train_batches: set[int],
    test_batches: set[int],
) -> tuple[PairedSpectraDataset, PairedSpectraDataset]:
    """按独立批次划分，并且只用训练集拟合两个模态的标准化参数。"""

    group_batch = np.asarray([batch_number(str(group)) for group in data.group_ids])
    train_mask = np.isin(group_batch, list(train_batches))
    test_mask = np.isin(group_batch, list(test_batches))
    if not train_mask.any() or not test_mask.any() or np.any(train_mask & test_mask):
        raise ValueError("训练/测试批次配置为空或发生重叠。")

    standardizer = ModalityStandardizer().fit(
        data.libs[train_mask],
        data.raman[train_mask],
    )
    train_libs, train_raman = standardizer.transform(
        data.libs[train_mask],
        data.raman[train_mask],
    )
    test_libs, test_raman = standardizer.transform(
        data.libs[test_mask],
        data.raman[test_mask],
    )
    train_dataset = PairedSpectraDataset(
        train_libs,
        train_raman,
        data.targets[train_mask],
    )
    test_dataset = PairedSpectraDataset(
        test_libs,
        test_raman,
        data.targets[test_mask],
    )
    return train_dataset, test_dataset


def build_models(
    num_outputs: int,
    task: str,
    embedding_dim: int,
) -> dict[str, tuple[torch.nn.Module, str]]:
    """构造四个共享相同输出任务的对照模型。"""

    return {
        "libs_only": (
            SingleModalNet("libs", num_outputs, task, embedding_dim, dropout=0.2),
            "libs",
        ),
        "raman_only": (
            SingleModalNet("raman", num_outputs, task, embedding_dim, dropout=0.2),
            "raman",
        ),
        "raw_concatenation": (
            EarlyFusionNet(num_outputs, task, embedding_dim, dropout=0.2),
            "paired",
        ),
        "dual_branch_fusion": (
            DualBranchFusionNet(num_outputs, task, embedding_dim, dropout=0.2),
            "paired",
        ),
    }


def run_comparison(
    data: SyntheticSpectra,
    task: str,
    num_outputs: int,
    train_batches: set[int],
    test_batches: set[int],
    epochs: int,
    batch_size: int,
    embedding_dim: int,
    learning_rate: float,
    seed: int,
    device: torch.device,
) -> dict[str, Any]:
    """在完全相同的数据划分上训练并评价四个模型。"""

    train_dataset, test_dataset = prepare_splits(
        data,
        train_batches,
        test_batches,
    )
    test_loader = DataLoader(test_dataset, batch_size=batch_size, shuffle=False)
    results: dict[str, Any] = {
        "task": task,
        "synthetic_data_warning": "仅用于代码烟雾测试，不代表真实仪器性能。",
        "train_samples": len(train_dataset),
        "test_samples": len(test_dataset),
        "models": {},
    }

    for model_index, (name, (model, input_mode)) in enumerate(
        build_models(num_outputs, task, embedding_dim).items()
    ):
        # 每个模型使用确定但不同的种子，并重新构造相同训练数据加载器。
        model_seed = seed + model_index
        set_seed(model_seed)
        generator = torch.Generator().manual_seed(model_seed)
        train_loader = DataLoader(
            train_dataset,
            batch_size=batch_size,
            shuffle=True,
            generator=generator,
        )
        optimizer = torch.optim.AdamW(
            model.parameters(),
            lr=learning_rate,
            weight_decay=1e-4,
        )
        losses: list[float] = []
        for _ in range(epochs):
            losses.append(
                train_one_epoch(
                    model,
                    train_loader,
                    optimizer,
                    task=task,
                    device=device,
                    input_mode=input_mode,
                )
            )

        outputs, targets = predict(
            model,
            test_loader,
            device=device,
            input_mode=input_mode,
        )
        if task == "classification":
            metrics = classification_summary(targets.numpy(), outputs.numpy())
        else:
            metrics = regression_summary(targets.numpy(), outputs.numpy())
        results["models"][name] = {
            "train_loss": losses,
            "metrics": metrics,
        }

        headline = (
            f"Macro-F1={metrics['macro_f1']:.3f}"
            if task == "classification"
            else f"RMSE={metrics['rmse_mean']:.4f}"
        )
        print(f"{task:14s} | {name:20s} | {headline}")

    return results


def parse_args() -> argparse.Namespace:
    """读取命令行参数。"""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--task",
        choices=("classification", "regression", "both"),
        default="both",
        help="运行分类、回归或两者。",
    )
    parser.add_argument(
        "--quick",
        action="store_true",
        help="使用更短光谱、更少重复和 1 个 epoch 完成快速烟雾测试。",
    )
    parser.add_argument("--epochs", type=int, default=None, help="覆盖默认 epoch 数。")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--output",
        type=Path,
        default=PROJECT_DIR / "outputs" / "demo_metrics.json",
    )
    return parser.parse_args()


def main() -> None:
    """创建合成数据、运行四模型对比并保存 JSON 指标。"""

    args = parse_args()
    if args.epochs is not None and args.epochs <= 0:
        raise ValueError("epochs 必须为正整数。")
    epochs = args.epochs if args.epochs is not None else (1 if args.quick else 10)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    set_seed(args.seed)
    all_results: dict[str, Any] = {
        "device": str(device),
        "seed": args.seed,
        "epochs": epochs,
    }

    if args.task in {"classification", "both"}:
        classification_data = make_classification_data(
            num_classes=10,
            batches_per_class=6,
            samples_per_batch=2 if args.quick else 10,
            libs_length=64 if args.quick else 256,
            raman_length=48 if args.quick else 128,
            seed=args.seed,
        )
        all_results["classification"] = run_comparison(
            classification_data,
            task="classification",
            num_outputs=10,
            train_batches={1, 2, 3, 4},
            test_batches={6},
            epochs=epochs,
            batch_size=32,
            embedding_dim=32 if args.quick else 128,
            learning_rate=1e-3 if args.quick else 1e-4,
            seed=args.seed,
            device=device,
        )

    if args.task in {"regression", "both"}:
        regression_data = make_regression_data(
            concentration_grid=(0.0, 0.1, 0.2)
            if args.quick
            else (0.0, 0.05, 0.10, 0.15, 0.20),
            batches_per_formulation=3,
            samples_per_batch=2 if args.quick else 5,
            libs_length=64 if args.quick else 256,
            raman_length=48 if args.quick else 128,
            seed=args.seed + 1,
        )
        all_results["regression"] = run_comparison(
            regression_data,
            task="regression",
            num_outputs=2,
            train_batches={1, 2},
            test_batches={3},
            epochs=epochs,
            batch_size=32,
            embedding_dim=32 if args.quick else 128,
            learning_rate=1e-3 if args.quick else 1e-4,
            seed=args.seed,
            device=device,
        )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(all_results, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"指标已保存到：{args.output}")


if __name__ == "__main__":
    main()

