# LIBS-Raman 多光谱融合文献综述

## 范围

本综述关注四类证据：LIBS-Raman 直接融合、光谱一维深度学习、液体与水溶液测量、多模态和三模态扩展。

检索优先选择原始论文、期刊官网和仪器论文。

Nature 或 Science 系列中尚未发现与“10类水溶液、LIBS-Raman 双分支深度学习”完全同构的研究。

因此，本项目不机械模仿单篇顶刊，而是组合不同层级的一手证据建立实验设计。

## 直接支持 LIBS-Raman 融合的研究

Hoehse 等将 10 种墨水的 Raman 与 LIBS 光谱合并到同一数据矩阵，并比较 PCA、SIMCA、PLS-DA 和 SVM。

组合数据优于任一单独光谱，说明元素组成和分子结构信息具有互补性。[1]

Campanella 等在黏土矿物识别中比较 LIBS、Raman 和低层融合，并对三套数据使用一致的数据划分。[2]

一致划分是本项目比较单模态与融合模型的必要条件。

矿石中层融合研究使用 ANOVA-PSO 选择 Raman-LIBS 变量并训练 CNN，融合准确率高于两个单模态模型。[3]

黄芪研究比较低层、中层和高层融合，ANOVA 选择 30 个变量后的 CNN 获得最高平均准确率。[4]

这些研究证明融合可能有效，但多数工作没有针对液体配方建立受控的“同阳离子、异阴离子”和“同阴离子、异阳离子”困难组。

本项目将这一点作为主要实验设计贡献。

## 顶级和高影响力期刊提供的方法论依据

Nature Communications 的病原菌研究使用一维残差网络处理低信噪比 Raman 光谱，并在独立患者分离株上验证。[5]

该研究的重要启示不是网络层数，而是独立样品验证能够排除样品制备批次造成的虚高表现。

Nature Photonics 的 stimulated Raman excited fluorescence 研究将 Raman 的化学特异性与荧光的高灵敏度结合。[6]

Nature Communications 的荧光-Raman 双模探针研究让荧光承担快速检测，让 Raman 承担高特异性验证。[7]

这两项工作支持未来三模态系统采用“互补角色”设计，而不是无差别堆叠变量。

Nature Communications 的仪器噪声学习工作强调需要学习和控制仪器噪声、漂移与测量条件。[8]

这支持本项目安排跨批次、跨容器和跨日测试。

Science Advances 的 SuperCam 研究和 SuperCam 仪器论文展示了 LIBS、Raman、发光和其他光学模态在同一任务中的互补使用。[9,10]

SuperCam 同时提醒我们，不同模态的采样足迹和时间窗口不同，数据对应关系必须显式记录。

## 一维卷积与多尺度特征

Deep Spectral CNN 使用残差学习处理 LIBS 仪器效应并完成定性与定量任务。[11]

这支持为分类和回归复用同一类 LIBS 编码器。

多尺度 Raman CNN 通过并行卷积结构提取不同宽度的弱谱峰，并使用池化、批归一化和 Dropout 限制过拟合。[12]

本项目据此为 LIBS 和 Raman 建立独立的多尺度一维编码器。

LIBS 分支优先使用较小卷积核识别窄发射线。

Raman 分支同时使用较小和较大卷积核识别尖峰、宽带和局部基线变化。

## 液体测量依据

液体 LIBS 容易受到飞溅、表面波动、快速淬灭和脉冲间变化影响。[13]

常见方案包括直接液面、液体射流、液滴、冷冻和转移到固体基底。

本项目不会预先假设课题组设备最适合哪一种方案，而是先进行三种处理方式的参数摸底。

Raman 可利用约 1047 cm^-1 的硝酸根峰进行水溶液定量。[14]

硫酸根也可通过特征峰与水 OH 带的相对强度进行定量。[15]

这些结果支持使用硝酸盐、硫酸盐或乙酸盐构建分子信息明确的水溶液体系。

## 数据泄漏与真实样本量

Raman 机器学习综述指出，光谱数据通常具有“谱线属于样品、样品属于受试者或批次”的层级结构。[16]

如果同一样品的重复谱线同时进入训练集和测试集，测试结果无法代表对新样品的泛化能力。

因此，每类 600 条谱线是测量重复数，不是 600 个独立配液样本。

本项目以配液批次作为最高划分单元，以容器和采集块作为次级分组。

## 本项目的研究空白与定位

现有直接融合研究主要集中在矿物、墨水、中药和固体样品。

本项目聚焦可控水溶液，用正交离子组合构造单模态容易混淆、融合后应改善的类别关系。

分类实验验证“是否识别配方”。

双组分回归实验验证“是否定量两个独立浓度”。

项目目标是形成严谨的入门研究和小论文，而不是仅凭大量重复谱线追求接近 100% 的准确率。

## 参考文献

1. Hoehse M, et al. Multivariate classification of pigments and inks using combined Raman spectroscopy and LIBS. https://doi.org/10.1007/s00216-011-5287-6
2. Campanella B, et al. Data fusion of laser-induced breakdown and Raman spectroscopies: Enhancing clay mineral identification. https://doi.org/10.1016/j.sab.2019.105657
3. Mid-level data fusion of Raman spectroscopy and laser-induced breakdown spectroscopy: Improving ores identification accuracy. https://doi.org/10.1016/j.aca.2022.340608
4. Ren L, et al. Rapid identification of Radix Astragali by data fusion of laser-induced breakdown spectroscopy and Raman spectroscopy coupled with deep learning. https://doi.org/10.1016/j.talanta.2024.127016
5. Ho CS, et al. Rapid identification of pathogenic bacteria using Raman spectroscopy and deep learning. https://doi.org/10.1038/s41467-019-12898-9
6. Xiong H, et al. Stimulated Raman excited fluorescence spectroscopy and imaging. https://doi.org/10.1038/s41566-019-0396-4
7. Pal S, et al. DNA-enabled rational design of fluorescence-Raman bimodal nanoprobes for cancer imaging and therapy. https://doi.org/10.1038/s41467-019-09173-2
8. Noise learning of instruments for high-contrast, high-resolution and fast hyperspectral microscopy and nanoscopy. https://doi.org/10.1038/s41467-024-44864-5
9. Udry A, et al. Compositionally and density stratified igneous terrain in Jezero crater, Mars. https://doi.org/10.1126/sciadv.abo3399
10. Maurice S, et al. The SuperCam instrument suite on the Mars 2020 rover. https://doi.org/10.1007/s11214-021-00807-w
11. Castorena J, et al. Deep spectral CNN for laser induced breakdown spectroscopy. https://doi.org/10.1016/j.sab.2021.106125
12. Interpretable multiscale convolutional neural network for classification and feature visualization of weak Raman spectra of biomolecules at cell membranes. https://pmc.ncbi.nlm.nih.gov/articles/PMC12038881/
13. Elemental analysis of liquid samples by laser induced breakdown spectroscopy: Challenges and potential experimental strategies. https://doi.org/10.1016/j.optlastec.2021.107622
14. Inorganic salts diluted in water probed by Raman spectrometry: Data processing and performance evaluation. https://doi.org/10.1016/j.snb.2014.11.108
15. Wang QQ, Sun Q. The quantitative analysis of Raman spectroscopy to sulfate ion in aqueous solution. https://pubmed.ncbi.nlm.nih.gov/27209744/
16. Machine learning of Raman spectroscopy data for classifying cancers: A review of the recent literature. https://pmc.ncbi.nlm.nih.gov/articles/PMC9222091/

