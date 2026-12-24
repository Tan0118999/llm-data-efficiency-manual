# 开源资料导读：去哪里找训练 Recipe？

[返回目录](../README.md) · [实验记录模板](../templates/experiment.md)

开源权重可以用来评测，训练脚本能说明实现，数据卡说明输入，消融实验才有机会解释取舍。读一个项目时，先分别找这四样东西；没公开的部分写「未知」，不要用别家的配比补空。

## 第一站：跟着一个团队做决定

**[The Smol Training Playbook · 原版](https://huggingface.co/spaces/HuggingFaceTB/smol-training-playbook)** · [社区简中译本](https://huggingface.co/spaces/fat-pig/smol-training-playbook-zh)

先搜索 `Ablation setup` 和 `Curating the data mixture`。SmolLM3 团队在目标规模 3B 上做 50B、100B token 的短训练，也从中间 checkpoint 分叉试验新配比。留意每类实验省下了什么成本、不能回答什么问题。翻译便于入门，参数和结论以原版为准。

练习：查找网页、数学和代码在各阶段的占比，按阶段 token 数算全程加权平均。直接取几个百分数的算术平均，隐含了各阶段等长的错误假设。

**[OLMo 3 技术介绍](https://allenai.org/blog/olmo3)** · [训练脚本](https://github.com/allenai/OLMo-core/tree/main/src/scripts/official/OLMo3) · [运行说明](https://docs.allenai.org/in_depth/training) · [Dolma 数据处理](https://docs.allenai.org/training_data/dolma)

沿着初始预训练、mid-training、长上下文扩展阅读。注意区分原始池、混合后的可用库存和实际训练量。例如官方介绍中的 Dolmino 从约 2.2T token 的池子抽取 100B 用于 mid-training。不能把 2.2T 计成训练消耗。复现时还要记录确切脚本版本、恢复点和实际停止步数。

## 第二站：学会验证数据处理决策

- [Stanford CS336 课程](https://cs336.stanford.edu/) · [数据处理讲义](https://github.com/stanford-cs336/lectures/blob/main/lecture_14.py) · [数据作业](https://github.com/stanford-cs336/assignment4-data)。先看 `data_mixing` 与 `simulated epoching`，再动手做清洗和去重。
- [FineWeb 消融记录](https://huggingface.co/spaces/HuggingFaceFW/blogpost-fineweb-v1) · [FineWeb2 代码](https://github.com/huggingface/fineweb-2) · [中文配置](https://github.com/huggingface/fineweb-2/blob/main/configs/cmn_Hani.yml)。把「过滤掉多少」和「模型效果如何」同时抄进笔记，关注失败方案。
- [DCLM 论文](https://arxiv.org/abs/2406.11794) · [DataTrove 工具](https://github.com/huggingface/datatrove)。前者看如何在受控训练流程中比较语料，后者看大规模处理如何拆成可复用步骤。
- [DataDecide 项目](https://allenai.org/blog/datadecide) · [公开评测数据](https://huggingface.co/datasets/allenai/DataDecide-eval-results)。直接用[配套练习](../labs/datadecide.md)检验小模型上的数据排序能否迁移。

## 第三站：带着实验问题读论文

**问题一：高质量数据能重复几遍？**

1. [Scaling Data-Constrained Language Models](https://arxiv.org/abs/2305.16264) · 比较重复与新数据。
2. [Datasets, Documents, and Repetitions](https://arxiv.org/abs/2503.07879) · 把数据质量和正则化放回比较。
3. [Scaling Laws for Mixture Pretraining Under Data Constraints](https://arxiv.org/abs/2605.12715) · 只重复稀缺来源，另一来源持续提供新数据。

读完后，对每篇各填一句：「重复了什么，与什么比，优化哪个指标？」可与[第三章](03-mixing.md)核对。

**问题二：有很多候选配比，怎样减少试错？**

- [DoReMi](https://arxiv.org/abs/2305.10429)：损失相对参考模型的变化如何影响各域权重？
- [RegMix](https://arxiv.org/abs/2407.01492)：代理实验的排名能否预测未见配比？
- [Olmix](https://allenai.org/blog/olmix)：新增或重构数据源后，哪些旧配比可以复用？如何避免搜索出库存无法支持的配方？

**问题三：从预训练切到后训练后，哪些经验要重新验证？**

对照 [Tülu 3](https://allenai.org/blog/tulu-3-technical)、[Open Instruct](https://github.com/allenai/open-instruct) 和 [TRL SFTTrainer 文档](https://huggingface.co/docs/trl/sft_trainer)。先核对数据集、对话模板、loss 掩码和评测，再比较训练轮数。

## 持续跟踪

关注 [Ai2 Blog](https://allenai.org/blog)、[Hugging Face Blog](https://huggingface.co/blog) 和 [arXiv · cs.CL](https://arxiv.org/list/cs.CL/recent)。按具体问题组合检索词，例如 `data mixture + repetition constraints`、`continual pretraining + forgetting`、`data selection + matched token budget`、`SFT + loss masking`。

每读一篇新资料，记录以下内容：原始链接与版本、模型规模、可用库存、实际训练量、对照组、主指标、公开代码与数据、失败条件、还缺哪项证据。引用仓库时，可在 GitHub 打开目标文件后按 `y` 获得固定到提交的链接，避免后续版本改变复现条件。
