# LIBS-Raman 液体融合入门项目

本目录包含一个面向初学者的双光谱分类与回归实验方案。

项目先建立可审计的单模态基线，再验证双分支特征融合是否在独立配液批次上产生真实增益。

## 推荐阅读顺序

1. `docs/literature_review.md`：理解证据基础和研究空白。
2. `docs/experimental_protocol.md`：理解样品、批次和采集流程。
3. `docs/data_and_splitting.md`：理解文件格式、配对和防泄漏规则。
4. `docs/model_and_analysis_plan.md`：理解模型、评价和消融实验。
5. `docs/triple_modal_roadmap.md`：理解荧光加入后的扩展路线。
6. `docs/paper_outline.md`：理解小论文的故事和最低证据要求。
7. `docs/implementation_plan.md`：查看代码实现和验证步骤。

## 代码原则

- 所有模型使用 Python 和 PyTorch。
- 代码包含中文注释。
- 默认输入是数值光谱，不把曲线绘制成图片。
- 训练、验证和测试按独立批次划分。
- 预处理统计量只能在训练集上拟合。
- 测试集只在模型和超参数冻结后评估一次。

## 当前状态

当前代码是可运行的研究原型和合成数据烟雾测试框架。

真实仪器数据接入前，需要按照 `docs/experimental_protocol.md` 完成参数摸底，并按 `docs/data_and_splitting.md` 生成清单文件。

## 快速运行

在项目根目录执行：

```powershell
python -m venv experiment\.venv
experiment\.venv\Scripts\python.exe -m pip install -r experiment\requirements.txt
experiment\.venv\Scripts\python.exe -m unittest discover -s experiment\tests -v
experiment\.venv\Scripts\python.exe experiment\scripts\train_demo.py --quick
```

演示会在同一批次级划分上比较四个模型，并把分类和回归指标写入 `outputs/demo_metrics.json`。

合成数据结果只能证明代码链路可运行，不能证明真实双光谱融合有效。
