"""用于 LIBS–Raman 多光谱融合的教学型 PyTorch 工具包。"""

from .data import PairedSpectraDataset, assert_group_disjoint
from .models import DualBranchFusionNet, EarlyFusionNet, SingleModalNet
from .metrics import classification_summary, regression_summary
from .preprocessing import ModalityStandardizer
from .synthetic import SyntheticSpectra, make_classification_data, make_regression_data

__all__ = [
    "DualBranchFusionNet",
    "EarlyFusionNet",
    "ModalityStandardizer",
    "PairedSpectraDataset",
    "SingleModalNet",
    "SyntheticSpectra",
    "assert_group_disjoint",
    "classification_summary",
    "make_classification_data",
    "make_regression_data",
    "regression_summary",
]
