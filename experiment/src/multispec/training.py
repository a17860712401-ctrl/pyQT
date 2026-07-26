"""适用于双分支分类和回归模型的简洁 PyTorch 训练循环。"""

from __future__ import annotations

from collections.abc import Iterable

import torch
from torch import nn


def loss_for_task(task: str) -> nn.Module:
    """为分类返回交叉熵，为回归返回 Smooth L1。"""

    if task == "classification":
        return nn.CrossEntropyLoss()
    if task == "regression":
        return nn.SmoothL1Loss()
    raise ValueError("task 只能是 'classification' 或 'regression'。")


def _prepare_targets(targets: torch.Tensor, task: str) -> torch.Tensor:
    """把标签转换为损失函数要求的数据类型。"""

    if task == "classification":
        return targets.long().view(-1)
    return targets.float()


def _forward_model(
    model: nn.Module,
    libs: torch.Tensor,
    raman: torch.Tensor,
    input_mode: str,
) -> torch.Tensor:
    """根据基线类型选择送入模型的模态。"""

    if input_mode == "paired":
        return model(libs, raman)
    if input_mode == "libs":
        return model(libs)
    if input_mode == "raman":
        return model(raman)
    raise ValueError("input_mode 只能是 'paired'、'libs' 或 'raman'。")


def train_one_epoch(
    model: nn.Module,
    loader: Iterable,
    optimizer: torch.optim.Optimizer,
    task: str,
    device: str | torch.device = "cpu",
    input_mode: str = "paired",
) -> float:
    """训练一个 epoch，并返回按样本数加权的平均损失。"""

    criterion = loss_for_task(task)
    model.to(device)
    model.train()
    total_loss = 0.0
    total_samples = 0

    for libs, raman, targets in loader:
        libs = libs.to(device=device, dtype=torch.float32)
        raman = raman.to(device=device, dtype=torch.float32)
        targets = _prepare_targets(targets.to(device), task)

        optimizer.zero_grad(set_to_none=True)
        outputs = _forward_model(model, libs, raman, input_mode)
        loss = criterion(outputs, targets)
        loss.backward()
        optimizer.step()

        batch_size = libs.shape[0]
        total_loss += float(loss.detach()) * batch_size
        total_samples += batch_size

    if total_samples == 0:
        raise ValueError("训练数据加载器为空。")
    return total_loss / total_samples


@torch.no_grad()
def predict(
    model: nn.Module,
    loader: Iterable,
    device: str | torch.device = "cpu",
    input_mode: str = "paired",
) -> tuple[torch.Tensor, torch.Tensor]:
    """按数据加载顺序返回全部模型输出和真实目标。"""

    model.to(device)
    model.eval()
    outputs: list[torch.Tensor] = []
    targets: list[torch.Tensor] = []

    for libs, raman, batch_targets in loader:
        libs = libs.to(device=device, dtype=torch.float32)
        raman = raman.to(device=device, dtype=torch.float32)
        outputs.append(_forward_model(model, libs, raman, input_mode).cpu())
        targets.append(batch_targets.cpu())

    if not outputs:
        raise ValueError("预测数据加载器为空。")
    return torch.cat(outputs), torch.cat(targets)
