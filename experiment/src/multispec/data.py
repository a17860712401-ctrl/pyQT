"""配对光谱数据结构和批次级数据泄漏检查。"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np


try:
    # PyTorch 是模型训练依赖；延迟处理可让数据检查在未安装时仍能运行。
    from torch.utils.data import Dataset as TorchDataset
except ImportError:  # pragma: no cover - 安装依赖后会走正常分支。
    TorchDataset = object  # type: ignore[assignment,misc]


def assert_group_disjoint(
    rows: Sequence[Mapping[str, Any]],
    group_key: str = "prep_batch_id",
    split_key: str = "split",
) -> None:
    """确认任一独立制备批次只属于一个数据集合。

    同一批次的多次重复测量高度相关。
    若把它们随机拆到训练集和测试集，测试结果会虚高。
    """

    group_to_splits: dict[str, set[str]] = defaultdict(set)
    for row_index, row in enumerate(rows):
        if group_key not in row or split_key not in row:
            raise KeyError(
                f"第 {row_index} 行必须同时包含 {group_key!r} 和 {split_key!r}。"
            )
        group_to_splits[str(row[group_key])].add(str(row[split_key]))

    leaked = {
        group: sorted(splits)
        for group, splits in group_to_splits.items()
        if len(splits) > 1
    }
    if leaked:
        details = "; ".join(
            f"{group}: {', '.join(splits)}" for group, splits in leaked.items()
        )
        raise ValueError(f"发现批次跨数据集合泄漏：{details}")


class PairedSpectraDataset(TorchDataset):
    """保存一一配对的 LIBS、Raman 光谱与监督目标。

    输入二维数组形状分别为 ``[样本数, LIBS变量数]`` 和
    ``[样本数, Raman变量数]``。
    取出单个样本时增加通道维，得到 Conv1d 所需的 ``[1, 长度]``。
    """

    def __init__(
        self,
        libs: np.ndarray,
        raman: np.ndarray,
        targets: np.ndarray,
    ) -> None:
        self.libs = np.asarray(libs, dtype=np.float32)
        self.raman = np.asarray(raman, dtype=np.float32)
        self.targets = np.asarray(targets)

        if self.libs.ndim != 2 or self.raman.ndim != 2:
            raise ValueError("LIBS 和 Raman 输入都必须是二维数组 [N, L]。")
        if self.targets.ndim not in (1, 2):
            raise ValueError("目标必须是一维分类标签或二维回归目标。")
        sample_counts = (len(self.libs), len(self.raman), len(self.targets))
        if len(set(sample_counts)) != 1:
            raise ValueError(
                "LIBS、Raman 和目标的样本数必须一致，"
                f"当前分别为 {sample_counts}。"
            )

    def __len__(self) -> int:
        """返回融合样本数量。"""

        return len(self.targets)

    def __getitem__(self, index: int):
        """返回 ``(libs[1,Ll], raman[1,Lr], target)``。"""

        try:
            import torch
        except ImportError as exc:  # pragma: no cover - 给用户更清楚的依赖提示。
            raise RuntimeError("读取训练样本前请先安装 PyTorch。") from exc

        libs_item = torch.from_numpy(self.libs[index]).unsqueeze(0)
        raman_item = torch.from_numpy(self.raman[index]).unsqueeze(0)
        target = torch.as_tensor(self.targets[index])
        return libs_item, raman_item, target

