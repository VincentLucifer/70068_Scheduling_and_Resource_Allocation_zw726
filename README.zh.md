# 70068 Scheduling and Resource Allocation

单机禁忌搜索，求解题目中 31 个工序的 `1|prec|sum T_j`。

英文说明在 `README.md`，和本文件逐段对应。两份以后一起改。本文件不放进提交用的 ZIP。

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
| `output/3.2/` | 同一拒绝法，在 `gamma` 和 `L` 的网格上跑，`K = 1000`。每次迭代一行。`table_gamma_L.txt` 是汇总表。 |
| `output/3.3/` | 惩罚法，`lambda` 取 0.1、1、10、100、1000。先从给定的初始调度出发，再从最早交货期顺序出发。`best_feasible.svg` 是图。`table_penalty_lambda.txt` 和 `table_edd_lambda.txt` 是汇总表。 |
| `output/summary.json` | 直接从搜索结果汇总的代价和调度。 |

## 怎么读一行

第 0 次迭代是初始调度。搜索会记录到第 `K` 次迭代，除非此前已经没有可接受的邻居而提前停止。

一行解给出 `k`、工序顺序和总延误。3.1 的日志里，`slot` 是相邻交换对左边那个工序的位置，从 1 起算；`pair` 是这一对工序号。

如果一次惩罚法搜索从未遇到可行调度，则 `best_schedule=[-]`。这表示最优可行记录是空的。迭代日志仍然在。下一行标成 `fallback=yes`，是交回去的 Kahn 调度，用来保证返回的调度可行。搜索没有找到这一行。

对这些运行的讨论在提交的 PDF 里。

## 报告与 Overleaf

Python 搜索只用标准库。准备报告是单独的步骤：`run_experiments.py` 调用 `plot.py` 中的 `BestFeasiblePlot` 生成 `output/3.3/best_feasible.svg`，而 `report/main.tex` 引用的是 `report/best_feasible.pdf`。运行实验不会自动更新这个 PDF。

如果已有 SVG，可以安装可选的转换包，在仓库根目录执行以下命令，不必重跑搜索：

```text
python -m pip install reportlab svglib
python -c "from svglib.svglib import svg2rlg; from reportlab.graphics import renderPDF; renderPDF.drawToFile(svg2rlg('output/3.3/best_feasible.svg'), 'report/best_feasible.pdf')"
```

将 `report/` 下的四个文件上传到 Overleaf 项目的同一目录：

```text
main.tex
opening.tex
newbests.tex
best_feasible.pdf
```

主文件设为 `main.tex`，编译器选择 pdfLaTeX，然后重新编译。代码结构图使用 TikZ 写在 `main.tex` 中，会随编译更新。下载最终 PDF 前检查两张图、表格引用和分页。如果更新已有 Overleaf 项目，先下载源文件备份，再替换文件。
