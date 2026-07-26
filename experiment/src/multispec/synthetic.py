"""用于验证代码流程的合成 LIBS–Raman 光谱。

这些数据只检查代码、维度和融合逻辑，不能替代真实仪器实验或性能结论。
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product

import numpy as np


@dataclass(frozen=True)
class SyntheticSpectra:
    """保存两个配对模态、监督目标和独立批次标识。"""

    libs: np.ndarray
    raman: np.ndarray
    targets: np.ndarray
    group_ids: np.ndarray


def _gaussian(axis: np.ndarray, center: float, width: float) -> np.ndarray:
    """在归一化横坐标上生成单个高斯峰。"""

    return np.exp(-0.5 * ((axis - center) / width) ** 2)


def _validate_lengths(libs_length: int, raman_length: int) -> None:
    if libs_length < 16 or raman_length < 16:
        raise ValueError("为形成可辨认峰形，两个模态的长度都至少应为 16。")


def make_classification_data(
    num_classes: int = 10,
    batches_per_class: int = 6,
    samples_per_batch: int = 10,
    libs_length: int = 256,
    raman_length: int = 128,
    seed: int = 42,
) -> SyntheticSpectra:
    """生成具有模态互补性的十类盐溶液式分类数据。

    类别 0–8 表示 3 种阳离子 × 3 种阴离子的组合，类别 9 表示水。
    LIBS 分支主要编码阳离子，Raman 分支主要编码阴离子。
    """

    if not 2 <= num_classes <= 10:
        raise ValueError("num_classes 必须位于 2 到 10。")
    if batches_per_class <= 0 or samples_per_batch <= 0:
        raise ValueError("批次数和每批样本数必须为正整数。")
    _validate_lengths(libs_length, raman_length)

    rng = np.random.default_rng(seed)
    libs_axis = np.linspace(0.0, 1.0, libs_length, dtype=np.float32)
    raman_axis = np.linspace(0.0, 1.0, raman_length, dtype=np.float32)
    cation_centers = (0.20, 0.48, 0.76)
    anion_centers = (0.24, 0.54, 0.82)

    libs_rows: list[np.ndarray] = []
    raman_rows: list[np.ndarray] = []
    labels: list[int] = []
    groups: list[str] = []

    for class_index in range(num_classes):
        is_water = class_index == 9
        cation_index = class_index % 3
        anion_index = class_index // 3

        if is_water:
            libs_template = np.zeros_like(libs_axis)
            raman_template = 0.08 * _gaussian(raman_axis, 0.50, 0.16)
        else:
            # LIBS 中设置一个强阳离子峰和一个较弱伴峰。
            libs_template = (
                1.4 * _gaussian(libs_axis, cation_centers[cation_index], 0.009)
                + 0.55
                * _gaussian(
                    libs_axis,
                    min(cation_centers[cation_index] + 0.055, 0.96),
                    0.014,
                )
                + 0.08 * (anion_index + 1) * _gaussian(libs_axis, 0.91, 0.025)
            )
            # Raman 中强峰主要由阴离子决定，阳离子只造成较小峰位/强度变化。
            raman_template = (
                1.25 * _gaussian(raman_axis, anion_centers[anion_index], 0.025)
                + 0.62
                * _gaussian(
                    raman_axis,
                    min(anion_centers[anion_index] + 0.105, 0.94),
                    0.04,
                )
                + 0.06 * (cation_index + 1) * _gaussian(raman_axis, 0.10, 0.035)
            )

        for batch_index in range(1, batches_per_class + 1):
            # 同一独立制备批次共享轻微浓度和基线偏移，模拟真实组内相关性。
            batch_scale = rng.normal(1.0, 0.035)
            libs_baseline = rng.normal(0.0, 0.012) * libs_axis
            raman_baseline = rng.normal(0.0, 0.018) * raman_axis
            group_id = f"C{class_index:02d}_B{batch_index:02d}"

            for _ in range(samples_per_batch):
                libs_signal = (
                    batch_scale * libs_template
                    + libs_baseline
                    + rng.normal(0.0, 0.045, libs_length)
                )
                raman_signal = (
                    batch_scale * raman_template
                    + raman_baseline
                    + rng.normal(0.0, 0.04, raman_length)
                )
                libs_rows.append(libs_signal.astype(np.float32))
                raman_rows.append(raman_signal.astype(np.float32))
                labels.append(class_index)
                groups.append(group_id)

    return SyntheticSpectra(
        libs=np.stack(libs_rows),
        raman=np.stack(raman_rows),
        targets=np.asarray(labels, dtype=np.int64),
        group_ids=np.asarray(groups),
    )


def make_regression_data(
    concentration_grid: tuple[float, ...] = (0.0, 0.05, 0.10, 0.15, 0.20),
    batches_per_formulation: int = 3,
    samples_per_batch: int = 5,
    libs_length: int = 256,
    raman_length: int = 128,
    seed: int = 43,
) -> SyntheticSpectra:
    """生成 NaCl–NaNO3 式双组分浓度回归数据。

    LIBS 强峰主要响应总钠浓度 ``c1+c2``，Raman 强峰主要响应硝酸根浓度 ``c2``。
    两个模态结合后，模型才更容易同时恢复 ``c1`` 和 ``c2``。
    """

    if len(concentration_grid) < 2 or any(value < 0 for value in concentration_grid):
        raise ValueError("浓度网格至少包含两个非负值。")
    if batches_per_formulation <= 0 or samples_per_batch <= 0:
        raise ValueError("批次数和每批样本数必须为正整数。")
    _validate_lengths(libs_length, raman_length)

    rng = np.random.default_rng(seed)
    libs_axis = np.linspace(0.0, 1.0, libs_length, dtype=np.float32)
    raman_axis = np.linspace(0.0, 1.0, raman_length, dtype=np.float32)
    sodium_peak = _gaussian(libs_axis, 0.43, 0.010)
    sodium_companion = _gaussian(libs_axis, 0.49, 0.014)
    nitrate_peak = _gaussian(raman_axis, 0.58, 0.026)
    nitrate_companion = _gaussian(raman_axis, 0.76, 0.042)

    libs_rows: list[np.ndarray] = []
    raman_rows: list[np.ndarray] = []
    targets: list[tuple[float, float]] = []
    groups: list[str] = []

    formulations = list(product(concentration_grid, repeat=2))
    for formulation_index, (c_nacl, c_nano3) in enumerate(formulations):
        total_sodium = c_nacl + c_nano3
        libs_template = 5.0 * total_sodium * sodium_peak + 2.0 * total_sodium * sodium_companion
        raman_template = 5.5 * c_nano3 * nitrate_peak + 2.4 * c_nano3 * nitrate_companion

        for batch_index in range(1, batches_per_formulation + 1):
            batch_scale = rng.normal(1.0, 0.025)
            group_id = f"F{formulation_index:02d}_B{batch_index:02d}"
            for _ in range(samples_per_batch):
                libs_signal = (
                    batch_scale * libs_template
                    + rng.normal(0.0, 0.035, libs_length)
                )
                raman_signal = (
                    batch_scale * raman_template
                    + rng.normal(0.0, 0.03, raman_length)
                )
                libs_rows.append(libs_signal.astype(np.float32))
                raman_rows.append(raman_signal.astype(np.float32))
                targets.append((c_nacl, c_nano3))
                groups.append(group_id)

    return SyntheticSpectra(
        libs=np.stack(libs_rows),
        raman=np.stack(raman_rows),
        targets=np.asarray(targets, dtype=np.float32),
        group_ids=np.asarray(groups),
    )
