# 70068 Scheduling and Resource Allocation

[English](README.md) | **简体中文**

单机禁忌搜索，求解题目中 31 个工序的 `1|prec|sum T_j`。

英文说明在 [README.md](README.md)，和本文件逐段对应。两份以后一起改。本文件不放进提交用的 ZIP。

## 课程报告

[批改后的课程报告（PDF）](report/zw726.pdf)

## 环境

Python 3.10 或更新版本。只用标准库，不用安装额外的包。

## 运行

在本目录执行：

```text
python run_experiments.py
```

这会跑完 3.1、3.2 和 3.3。每一次运行在 `output/` 下写一个文本文件。

## 代码

`instance.py` 存放加工时间、交货期、38 条前驱边，以及题目给定的初始调度 `X0`。

`tabu.py` 是搜索。`tabu_search` 接收上面这些数组，以及禁忌长度 `L`、阈值 `gamma`、迭代上限 `K`，和方法 `rejection` 或 `penalty`。同一文件用 Kahn 算法生成一个可行初始调度：多个工序同时就绪时，取编号最小的。它也生成最早交货期顺序。那个顺序可以违反前驱，是 3.3 里用的不可行起点，不是可行初始解生成器。

`run_experiments.py` 是唯一选择 3.1 到 3.3 数值设置的地方。

`plot.py` 只负责画图。`BestFeasiblePlot` 接收每一次迭代的最优可行代价，写出 SVG。搜索用的参数仍在 `run_experiments.py`。

## 换一套数据

作业从 1 编号。在 `instance.py` 里改 `P`（加工时间）、`D`（交货期）、`EDGES`（`(i, j)` 表示 `i` 必须在 `j` 开始前完成）和 `X0`。`P` 的长度是 `n`。`D` 和 `X0` 必须是这个长度，且 `X0` 必须是满足全部前驱约束的 `1..n` 排列。完整实验入口始终需要这个可行起点，用于拒绝法实验和从可行解出发的惩罚法实验。前驱边必须构成有向无环图。然后 `python run_experiments.py` 会用新列表跑 3.1 到 3.3。

任意有向无环图的可行起点是 `tabu.py` 里的 `topological_schedule(n, EDGES)`：Kahn 算法，多个工序同时就绪时取编号最小的。拒绝法要求起点可行。惩罚法可以从不可行顺序出发，传入 `method="penalty"` 且 `lam` 大于 0。也可以直接调用 `tabu_search` 只跑一次：

```text
from instance import P, D, EDGES
from tabu import tabu_search, topological_schedule, write_trace

x0 = topological_schedule(len(P), EDGES)
result = tabu_search(P, D, EDGES, x0, L=20, gamma=10, K=1000, method="rejection")
write_trace(result, "output/other.txt")
```

## 输出

| 路径 | 内容 |
| --- | --- |
| `output/3.1/` | 拒绝法，`L = 20`，`gamma = 10`，分别在 `K = 10`、`100`、`1000` 停下。日志里列出检查过的每一个邻居。 |
| `output/3.2/` | 同一拒绝法，在 `gamma` 和 `L` 的网格上跑，`K = 1000`。每份日志记录每次迭代的调度和代价、所有检查过的邻居及其处理结果，以及最终结果。`table_gamma_L.txt` 是汇总表。 |
| `output/3.3/` | 惩罚法，`lambda` 取 0.1、1、10、100、1000。先从给定的初始调度出发，再从最早交货期顺序出发。`best_feasible.svg` 是图。`table_penalty_lambda.txt` 和 `table_edd_lambda.txt` 是汇总表。 |
| `output/summary.json` | 直接从搜索结果汇总的代价和调度。 |

## 阅读运行日志

每条 `k=...` 记录给出当前工序顺序（`schedule`）及其总拖期（`tardiness`）。`k=0` 是初始调度。搜索在第 `K` 次迭代停止；如果此前已没有可接受的邻居，则提前停止。

三个实验部分都包含邻居记录，描述进入下一次迭代前检查过的交换。`slot` 是左侧工序的位置，从 1 开始计数；`pair` 是参与交换的两个工序编号。`decision` 说明该交换被接受、被拒绝，还是因违反前驱约束而跳过。一旦接受某个邻居，搜索就进入下一次迭代，不再检查本轮剩余的邻居。

`gbest` 是截至当前迭代的历史最小搜索代价：拒绝法使用总拖期，惩罚法使用含惩罚项的代价。惩罚法日志中的 `best_feasible` 单独记录历史最佳可行总拖期。

惩罚法日志区分三个数值：

- `tardiness`：当前调度的总拖期，不包含惩罚项。
- `search_cost`：总拖期加上前驱约束惩罚，用于评价交换。
- `best_feasible`：截至当前迭代访问过的可行调度中的最小总拖期；`-` 表示尚未访问过可行调度。

如果搜索始终没有访问过可行调度，末尾会显示 `best_schedule=[-]`。下一条 `fallback=yes` 记录给出由 Kahn 算法生成的可行顺序，而不是搜索找到的解。

## 图片生成

运行 `python run_experiments.py` 也会生成 `output/3.3/best_feasible.svg`。脚本收集每次迭代的历史最佳可行总拖期，将这些记录传给 `plot.py` 中的 `BestFeasiblePlot`，由它仅使用 Python 标准库写出 SVG。

图中比较拒绝法与 `lambda = 0.1`、`10`、`1000` 的惩罚法结果。横轴是迭代编号，纵轴是截至当前迭代找到的最佳可行总拖期，不包含惩罚项。水平段表示这些迭代中没有找到更好的可行调度。

使用浏览器打开 SVG 文件即可查看图片。
