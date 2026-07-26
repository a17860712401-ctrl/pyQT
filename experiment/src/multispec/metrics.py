"""不依赖 scikit-learn 的分类和回归评价指标。"""

from __future__ import annotations

from typing import Any

import numpy as np


def _safe_divide(numerator: float, denominator: float) -> float:
    """分母为零时返回 0，避免小类别指标产生异常。"""

    return float(numerator / denominator) if denominator else 0.0


def _softmax(logits: np.ndarray) -> np.ndarray:
    """用数值稳定方式把 logits 转为概率。"""

    shifted = logits - np.max(logits, axis=1, keepdims=True)
    exponentials = np.exp(shifted)
    return exponentials / exponentials.sum(axis=1, keepdims=True)


def _binary_roc_auc(labels: np.ndarray, scores: np.ndarray) -> float:
    """用平均秩统计量计算二分类 ROC-AUC，并正确处理相同分数。"""

    binary = np.asarray(labels, dtype=np.int64)
    values = np.asarray(scores, dtype=np.float64)
    positive_count = int(binary.sum())
    negative_count = len(binary) - positive_count
    if positive_count == 0 or negative_count == 0:
        return float("nan")

    order = np.argsort(values, kind="mergesort")
    sorted_values = values[order]
    ranks = np.empty(len(values), dtype=np.float64)

    start = 0
    while start < len(values):
        end = start + 1
        while end < len(values) and sorted_values[end] == sorted_values[start]:
            end += 1
        # 秩从 1 开始；相同分数共享其覆盖秩的平均值。
        average_rank = ((start + 1) + end) / 2.0
        ranks[order[start:end]] = average_rank
        start = end

    positive_rank_sum = float(ranks[binary == 1].sum())
    mann_whitney_u = positive_rank_sum - positive_count * (positive_count + 1) / 2
    return float(mann_whitney_u / (positive_count * negative_count))


def classification_summary(
    labels: np.ndarray,
    logits: np.ndarray,
) -> dict[str, Any]:
    """计算多分类 Accuracy、Macro-F1、平衡准确率和 OVR ROC-AUC。"""

    y_true = np.asarray(labels, dtype=np.int64)
    raw_scores = np.asarray(logits, dtype=np.float64)
    if y_true.ndim != 1 or raw_scores.ndim != 2:
        raise ValueError("labels 必须为 [N]，logits 必须为 [N, C]。")
    if len(y_true) != len(raw_scores) or len(y_true) == 0:
        raise ValueError("labels 和 logits 必须具有相同且非零的样本数。")

    num_classes = raw_scores.shape[1]
    if num_classes < 2:
        raise ValueError("分类至少需要两个输出类别。")
    if y_true.min() < 0 or y_true.max() >= num_classes:
        raise ValueError("分类标签必须位于 [0, C-1]。")

    predictions = raw_scores.argmax(axis=1)
    probabilities = _softmax(raw_scores)
    confusion = np.zeros((num_classes, num_classes), dtype=np.int64)
    for true_label, predicted_label in zip(y_true, predictions, strict=True):
        confusion[true_label, predicted_label] += 1

    per_class: list[dict[str, float | int]] = []
    recalls: list[float] = []
    f1_scores: list[float] = []
    auc_values: list[float] = []
    for class_index in range(num_classes):
        true_positive = int(confusion[class_index, class_index])
        support = int(confusion[class_index].sum())
        predicted_count = int(confusion[:, class_index].sum())
        precision = _safe_divide(true_positive, predicted_count)
        recall = _safe_divide(true_positive, support)
        f1 = _safe_divide(2 * precision * recall, precision + recall)
        auc = _binary_roc_auc(
            (y_true == class_index).astype(np.int64),
            probabilities[:, class_index],
        )

        if support > 0:
            recalls.append(recall)
            f1_scores.append(f1)
        if np.isfinite(auc):
            auc_values.append(auc)
        per_class.append(
            {
                "class_index": class_index,
                "support": support,
                "precision": precision,
                "recall": recall,
                "f1": f1,
                "ovr_roc_auc": auc,
            }
        )

    return {
        "accuracy": float(np.mean(predictions == y_true)),
        "balanced_accuracy": float(np.mean(recalls)),
        "macro_f1": float(np.mean(f1_scores)),
        "macro_ovr_roc_auc": float(np.mean(auc_values)) if auc_values else float("nan"),
        "confusion_matrix": confusion.tolist(),
        "per_class": per_class,
    }


def regression_summary(
    targets: np.ndarray,
    predictions: np.ndarray,
) -> dict[str, Any]:
    """逐目标计算 MAE、RMSE 和 R²，并给出宏平均。"""

    y_true = np.asarray(targets, dtype=np.float64)
    y_pred = np.asarray(predictions, dtype=np.float64)
    if y_true.ndim == 1:
        y_true = y_true[:, None]
    if y_pred.ndim == 1:
        y_pred = y_pred[:, None]
    if y_true.shape != y_pred.shape or y_true.size == 0:
        raise ValueError("targets 和 predictions 必须具有相同且非零的 [N, T] 形状。")

    errors = y_pred - y_true
    mae = np.mean(np.abs(errors), axis=0)
    rmse = np.sqrt(np.mean(errors**2, axis=0))
    residual_sum = np.sum(errors**2, axis=0)
    total_sum = np.sum((y_true - y_true.mean(axis=0)) ** 2, axis=0)
    r2 = np.divide(
        1.0 * (total_sum - residual_sum),
        total_sum,
        out=np.full_like(total_sum, np.nan),
        where=total_sum > 0,
    )

    return {
        "mae_per_target": mae.tolist(),
        "rmse_per_target": rmse.tolist(),
        "r2_per_target": r2.tolist(),
        "mae_mean": float(np.mean(mae)),
        "rmse_mean": float(np.mean(rmse)),
        "r2_mean": float(np.nanmean(r2)) if np.isfinite(r2).any() else float("nan"),
    }

