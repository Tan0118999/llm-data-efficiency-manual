# 公开实验室 · 小模型选出的数据，大模型还会选吗？

[返回目录](../README.md) · [如何做消融](../docs/04-experiments.md)

**需要浏览器和网络，不需要下载模型或训练。** 本练习使用 Ai2 的 [DataDecide 项目](https://allenai.org/blog/datadecide)公开结果。项目在 25 种语料、14 种模型规模上开展实验，并发布了中间 checkpoint 的评测结果。

目标：在 ARC-Challenge 任务上，用 150M 模型比较 `DCLM-Baseline` 和 `FineWeb-Edu`，再检查 1B 模型是否支持相同选择。这个练习只评估两个候选，不复现整篇论文。

## 1. 先看数据结构

打开 [DataDecide 评测结果](https://huggingface.co/datasets/allenai/DataDecide-eval-results/viewer/default/train)，在 Data Studio 选择 [SQL Console](https://huggingface.co/docs/hub/datasets-viewer-sql-console)。`train` 是结果表的 split 名，并不表示这里存放了预训练原文。

```sql
SELECT data, COUNT(DISTINCT seed) AS seeds,
       COUNT(DISTINCT tokens) AS checkpoints, MAX(tokens) AS max_tokens
FROM train
WHERE params = '150M' AND task = 'arc_challenge'
GROUP BY data
ORDER BY data;
```

确认两个候选都出现。若未来数据集改名，按实际返回的名字修改下一条查询。`params` 是模型规模，`data` 是数据方案，`seed` 是训练种子标签，`tokens` 是训练进度，`metrics` 是一串指标文本。

## 2. 对齐两份配方的训练进度

以下查询只取两个候选都有记录的最大非零 token 预算，不拿一边的训练早期与另一边的末期比较。

```sql
WITH runs AS (
    SELECT data, seed, tokens, metrics
    FROM train
    WHERE params = '150M' AND task = 'arc_challenge'
      AND data IN ('DCLM-Baseline', 'FineWeb-Edu') AND tokens > 0
), shared_budgets AS (
    SELECT tokens FROM runs
    GROUP BY tokens HAVING COUNT(DISTINCT data) = 2
)
SELECT tokens, data, seed, metrics
FROM runs
WHERE tokens = (SELECT MAX(tokens) FROM shared_budgets)
ORDER BY data, seed;
```

展开每行的 `metrics`，统一读取 `acc_raw`，即使用原始打分方式时的准确率。不要把 `predicted_index_raw` 当作准确率，也不要把不同归一化方法混在一起。

核对每个候选是否具有相同的一组种子，且每个种子只有一行。若缺失，先检查原因，必要时选更早的共同预算并报告选择标准。没有共同预算时不做直接比较。对结果文本不需要执行任何代码。

## 3. 先预测，再核对

1. 为每个数据方案列出所有种子的 `acc_raw`，计算平均准确率和最大、最小值。观察相同种子标签下哪一方获胜。
2. 记下 `100 × (FineWeb-Edu 平均准确率 − DCLM-Baseline 平均准确率)`，单位为百分点。若差值小、种子间方向不一致，可选择「证据不足」。
3. **先写下预测。** 将两段查询中的 `150M` 改成 `1B`，再跑一次。每个规模内保持预算一致；不同规模的最终训练 token 数本来就可能不同。
4. 比较两次差值的方向。若排序改变，换一个更早的共同预算观察变化，再考虑换评测指标。换指标后的结果记作探索性分析，不覆盖第一次结论。

## 4. 提交一段能被复查的结论

> 在数据集版本 ___、任务 ___、指标 ___ 下，150M 模型在 ___ token 时，两种配方相差 ___ 个百分点；1B 模型在 ___ token 时相差 ___ 个百分点。各自覆盖 ___ 个种子。我的初始判断是 ___；放大后 ___。下一项最值得验证的是 ___。

如果排序一致，只能说这一次选择在这两组训练设置之间迁移成功。不能说某语料对所有模型都更好。项目报告的约 80% 决策准确率是其特定实验的汇总结果，不是每个新任务的成功概率。
