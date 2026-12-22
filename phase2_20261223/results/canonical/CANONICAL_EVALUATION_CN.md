# P5 Phase 2 统一评价口径：T_dual 与 minC

**结论：能统一，而且已经落成机器可读的 canonical 表。** 关键不是把原始数字硬凑成一列，而是把两个东西分开：

1. `minC` 统一成**相对消费地板的比率**；
2. `T_dual` 统一成**有效公共索取率**下的会计极限，而不是一个独立制度。

原始结果不删不改，统一层单独写在 `results/canonical/`，避免覆盖 Agent 原始输出。

## 1. minC：统一用 `minC_ratio = min_t C_t / C_floor`

Phase 2 各 Agent 的 `minC` 原始口径不同：

- `p2_capital`、`p2_buyout`、`p2_delivery` 的 `minC` 是消费/GDP 水平（地板 0.30）；
- `p2_global` 的 `minC` 实际是 `C/Cmin` 比率；
- `p2_politics` 的 `minC` 与 `C_min_over_Cmin` 也不完全同分母。

因此不能直接拿两列 `minC` 比大小。统一列定义：

- `minC_raw`：原表 `minC`，原样保留；
- `minC_ratio = min_t C_t / C_floor`：无单位，所有模型可比的唯一消费地板指标；
- `minC_ratio >= 1` 即通过；`minC_floor_pass` 为布尔；
- `minC_ratio_source` 记录该行是从 `consumption_floor_ratio`、`C_min_over_Cmin` 还是 `minC_raw/0.30` 得到，防止静默混口径。

结果：4,234 行全部有 `minC_ratio`；其中 1,545 行 `minC_ratio >= 1`。`p2_global` 的 1.929 不再被误读成“消费 192.9% 的 GDP”，它只是 `C/Cmin`；`p2_capital` 的 0.307 则是消费/GDP 水平。统一后两者按 `minC_ratio` 可直接比较。

## 2. T_dual：用有效公共索取率 `claim_eff` 统一

设资本收入税率为 `τ_K`，公共股权/可征用份额为 `θ`。按共同口径，公共部门对资本收入的**有效索取率**是两者并集：

\[
\text{claim\_eff}=1-(1-\tau_K)(1-\theta)=\tau_K+\theta(1-\tau_K).
\]

- `T_tax`：τ=1, θ=0 → `claim_eff=1`；
- `T_equity`：τ=0, θ=1 → `claim_eff=1`；
- `T_mixed`：τ=.5, θ=.5 → `claim_eff=.75`；
- `T_dual`：τ=1, θ=1 → `claim_eff=1`，**不是 2**。

在“θ 是税后利润股权份额”的共同口径下，股权分红份额为 `θ(1−τ)`；所以 τ=1 时股权分红为 0，`T_dual` 在公共收入上等于 `T_tax`，不是“双重索取”额外多拿一次。`T_dual` 统一标为 `T_public_full`，`regime_role=accounting_limit`，不进入制度排名。

如果模型把 θ 解释为税前资本所有权，公共索取仍是 θ 加上政府对私人部分的税，合计仍是 `1-(1-τ)(1-θ)`；只是股权分红记法改为 θ，不能把 τ+θ 直接相加。两条口径都必须回到这个并集公式。

### 原模型之间的 T_dual 实现差异

用同一模型、同一校准的 T_tax / T_equity 做最近邻比较（`dual_impl_class`）：

| Agent | T_dual 数值上更像 |
|---|---|
| `p2_capital`（low/base/high） | `tax_equivalent` |
| `p2_buyout`（low/base/high） | `equity_equivalent` |
| `p2_global`（unilateral/coordination/capital_control） | `tax_equivalent` |
| `p2_politics`（base） | `equity_equivalent` |
| `p2_politics`（low） | `tax_equivalent` |

这说明 Phase 2 的 `T_dual` 在不同 Agent 里没有统一实现：有的按纯税终局处理，有的按公共股权/买断终局处理。因此：

- **可以比较**：统一看 `claim_eff=1` 下的 `minC_ratio`、`Omega_min`、`A_end/GDP`、`K/Y`、`Y_end`、债务、治理、binding_gate；
- **不能排名**：`T_dual` 不是独立制度，只作会计极限；制度排名只用 `T_tax`、`T_equity`、`T_mixed`、`T_buyout` 四类。

## 3. 统一评价协议：先过门，再比向量，不做黑箱单分数

所有终局统一成下面这个评价向量，不把不同模型硬压成一个任意加权总分：

1. **门槛向量**：`minC_floor_pass`、`omega_pass`、`debt_pass`、`accounting_pass`、`structural_viable`；
2. **状态**：`feasible_structural` / `accounting_only` / `infeasible`；
3. **结果向量**：`minC_ratio`、`Omega_min`、`A_end/GDP`、`K_end/GDP`、`Y_end_index`、`debt_end/GDP`、`governance_cost`、`inflation_max`、`q_effective`、`binding_gate`；
4. **排序规则**：先看结构可行与消费地板；再在可行者中看 Pareto 向量（产出、资本、公共收入、债务、治理），不再造一个无理论权重的综合分数；
5. **模型特有的门**（资本流动、治理、政治合法性）仍保留在 `viable` 与 `binding_gate` 内，不能把不同模型的门混成一个总答案。`viable` 是模型自报的结构可行，跨模型比较时要同时看 `phase2_success`（会计层）和 `binding_gate`。

## 4. 产物

目录：`phase2_20261223/results/canonical/`

- `Phase2_model_zoo_canonical.csv`：4,234 行全表 + 统一列；
- `Phase2_model_zoo_canonical_compact.csv`：关键字段；
- `Phase2_terminal_canonical.csv`：56 行终局同口径表；
- `Phase2_terminal_canonical_summary.csv`：按 agent/calibration/terminal 聚合；
- `Phase2_T_dual_audit.csv`：11 行 T_dual 审计（含 tax_equivalent / equity_equivalent 判定）；
- `CANONICAL_EVALUATION.md`：英文口径说明。

统一层不改变任何 Phase 1/P4/P3 文件，也不修改 Agent 原始输出。