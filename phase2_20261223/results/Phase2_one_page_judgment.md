# P5 Phase 2 一页综合判断（2026-12-23，canonical 口径修订）

**判断：`θ=1` 不是“必死”，也不是“按按钮就到 1”。它是低摩擦、协调/低移动性、高交付能力、可信慢买断同时成立时的条件可行终局；base/high 摩擦下仍不可行。Phase 1 的“θ=1 且 τ=1 最脆”主要是把 `flight_tau` 与 `flight_theta` 相加进同一 `q` 的设定产物，不能当制度事实。**

**口径说明（本版起统一）：** 消费地板一律用 `minC_ratio = min_t C_t / C_floor`（≥1 通过），不再直接比较各模型的原始 `minC`；公共索取一律用 `claim_eff = 1-(1-τ_K)(1-θ)`；`T_dual (τ=1,θ=1)` 标为 `T_public_full`、只作会计极限，`regime_rank_eligible=False`。56 个终局行：`feasible_structural 4`（其中 3 个可排名）、`accounting_only 10`、`infeasible 42`。机器可读表见 `results/canonical/Phase2_terminal_canonical.csv`，口径说明见 `CANONICAL_EVALUATION_CN.md`。

## 1. 账本与 `A_end/GDP=1`

- 无劳动稳态下 `cap_inc=Y`。若 `q=1`、无治理/公共投资扣减，`T_tax(τ=1)` 或 `T_equity(θ=1)` 都有 `A=GDP`；这是会计极限，不是账本闭合条件。
- 五个结构模型 `ledger_gap_max` 最大 `7.22e-16`，账本均闭合。结构模型 `A_end/GDP` 只到 0.3–0.9（capital base `T_tax .713 / T_equity .570`；buyout low `T_tax .775 / T_equity .786`；global base 协调 `T_tax .834 / T_equity .709`），缺口是 `q_admin·q_reloc·q_gov` 的捕获损失（`realization_gap = claim_eff - A_end/GDP`），不是漏账。
- **结论：`A_end/GDP=1` 是“完全捕获极限”，不是“账本闭合定理”。**

## 2. 四个终局（canonical 同口径：`minC_ratio`、`Ω_min`、`A/GDP`、`K/Y`、`Y_end`）

| 终局 | `claim_eff` | 消费地板 `minC_ratio` | 投资/资本 | 治理 | 合法性/过渡 | 判断 |
|---|---:|---|---|---|---|---|
| `T_tax` | 1 | capital 三档恒 `.50`（`TM_ent=.30, μ=.5` 待遇上限产物，与融资无关）；buyout low `1.02` 可过、base `.48` 破 | 最差：`K/Y .85–1.12`、`I/Y .04–.06`、`Y_end .05–.48` | 无股权治理成本 | politics base Ω 全 `<1`；低摩擦仅 A 路 | 高公共流入、低资本留存，不是自动最稳 |
| `T_equity` | 1 | low `1.01–1.24` 可过（buyout low `feasible_structural`）；capital base `1.24` 但 `viable=False`（capital_flow）；base buyout `.53` 破 | buyout low `K/Y 2.60`、`Y_end .756`；capital base `K/Y .849` 因外流 | `.04–.12/GDP`，q 折价 | 买断可信度、CC/KC 绑定；base/high 债务陷阱 | 有条件可行，依赖治理+交付+协调 |
| `T_mixed` | .75（capital/global `.5/.5`）或 .675（buyout `.35/.5`） | capital base `.92`、buyout base `.45` 贴地板/破；**capital high `1.08`、`feasible_structural`**（唯一在 high 摩擦下结构可行的排名终局） | 资本保留最好：`K/Y 2.1–2.8`、`Y_end .52–.78` | 较低 | 压力分摊，政治可行性较好 | 最像可谈判中间态，不是终局 1 |
| `T_buyout` | →1（θ 分期到 1） | low `1.02`，`feasible_structural`；base `.45–.53`、high `.18` 破 | low `K/Y 2.69`、`Y_end .77`；base/high 债务陷阱（`debt_end=50×GDP` 护栏） | 过渡期 `.04/GDP` | 依赖补偿可信度、债务上限、时滞 | 只在低摩擦可行；成本跨期，不消除 q |
| `T_public_full`（原 `T_dual`） | 1（**不是 2**） | capital/global 数值上=`T_tax`，buyout=`T_equity`（见 `dual_impl_class`） | — | — | 不是独立制度 | 剔除出制度排名，仅作会计极限 |

**统一口径后新看出来的两件事：**

1. **global 模型的消费地板失败与融资制度无关。** 单边/协调/管制三种制度、四个终局的 `minC_ratio` 全是 `.699`（只有 `T_mixed .96–1.0` 略高是因为其 μ 路径不同）。协调把 `Ω` 从 1.25–1.53 拉到 1.69–2.05、`A/GDP` 从 .53 拉到 .83，但消费地板纹丝不动——这是 `μ=.5` 的交付门，不是税基门。全球制度解决第一道门，不解决第二道门。
2. **capital 模型的 `T_tax` `.50` 是待遇上限假设，不是融资失败。** `Ω=4.25`（low）仍只有 `.50`，因为 `TM_ent=.30`、`μ=.5` 把转移封在 `.15Y`。读 capital 表时必须同时看 `Ω` 和 `minC_ratio`，不能只看后者。

## 3. “θ=1 且 τ=1 最脆”是假象还是真命题？

- **主要是 Phase 1 设定假象。** S1 mild 下 `flight_tau=.575`、`flight_theta=.500` 相加后 combined flight `.075`，`q=.058`、`Ω=.280`；这是同一括号内两个线性惩罚的算术叠加，没有结构机制。
- **结构模型不复现。** capital base `T_dual` 与 `T_tax` 的 `q=.7125`、`K/Y=.849`、`I/Y=.059`、`A/GDP=.7125` 同值（`tax_equivalent`）；global 协调 `T_dual Ω=1.980` vs `T_tax 1.989`；buyout low `T_dual`≈`T_equity`（`equity_equivalent`），不是双重索取。
- **但真成本仍在：** `τ=1` 压投资/引发资本外流；`θ=1` 压治理/公共投资效率并需要买断。不是“两个乘数叠加更脆”，而是两条管道各自需要配套制度。
- **canonical 层的处理：** 11 行 `T_dual` 审计（`Phase2_T_dual_audit.csv`）显示 capital/global/politics-low 实现为 `tax_equivalent`，buyout/politics-base 为 `equity_equivalent`。因此它只能按 `claim_eff=1` 下的结果向量对照，不能作为第五种制度进入排名。若要让源模型本身一致，需在 Phase 3 统一引擎中把 `equity_base=after_tax` 写死。

## 4. 如果 θ=1 不可行，卡在哪？

base/high 下六道门同时卡：

1. **资本流动/全球协调：** global base 单边 `m=.6` 留存 `.147`、`m=.9` 留存 `.014`、`Ω=.520`；协调把留存拉到 `.565`、`Ω 1.5–1.9`，但 `μ=.5` 仍使 `minC_ratio=.699` 破地板。需要全球最低税+AI 算力/能源登记+信息交换+居民/登记地征税；碎片化俱乐部不够，管制截住 .95 但有效率/影子损失。
2. **过渡债务/补偿：** buyout base/high 0/720 viable；low 154/720。fast H5 债务峰值 `.896`、通胀 `.139`；base/high 稳态都撞 50× 债务护栏。
3. **交付转化 μ：** θ=1 私人留存=0；`μ=.5` 时消费 `.21Y<.30Y`；delivery 全网格 μ=.3 0/7695、μ=.5 4.4%、μ=.8 29.1%；universal `rate=.3` 全灭，角点需 μ=.8 + rate≥.5 + bridge + A/GDP≥.525。
4. **治理/公共投资效率：** `T_equity` 治理 `.04–.12/GDP`；buyout low 需 `eff_pub=1.0, crowd=+.15`；base/high 不满足。
5. **政治合法性：** politics base B/C/D viable 0/1296；低摩擦仅 A 路 144/1296 viable；需要 delivery-first + 5–10 年 + 时滞≤1（稳路径 10–20 年），不是单纯拉长。
6. **税基定义/征管：** q_admin .7–1.0；需要 AI 任务/算力登记、利润归属规则、AC≥.60、1–2 年时滞显式化。

## 5. 如果可行：时间表与代价（仅低摩擦下界，`minC_ratio` 口径）

低摩擦设定：`gov_loss 0`、`m=.30`、`μ=.80`、`eff_pub=1.0`、`crowd=+.15`；配合协调/低移动性。

| 路径 | 债务峰值/GDP | 通胀峰值 | `minC_ratio` | 期末 K/Y | 期末 Y_end | 治理/GDP |
|---|---:|---:|---:|---:|---:|---:|
| 5 年 buyout-first（快但贴上限） | .896 | .139 | 1.00 | 2.57 | .759 | .042 |
| 10 年 buyout-first | .887 | .085 | 1.02 | 2.69 | .771 | .043 |
| 10 年 mixed | .643 | .113 | 1.00 | 2.60 | .764 | .042 |
| 20 年 mixed（更稳） | .520 | .069 | 1.01 | 2.73 | .780 | .043 |
| 20 年 tax-first（消费余量大） | .701 | .068 | 1.19 | 2.81 | .781 | .040 |
| 30 年 tax-first | .433 | .054 | 1.19 | 2.91 | .797 | .041 |

所有可行路径的 `minC_ratio` 都贴在 1.0–1.2，**没有一条路径给出宽裕的消费余量**；这是低摩擦下界，不是 base/high 的可行承诺。对照：`expropriation`（无补偿征用）在 buyout 模型内债务 .39、通胀 .02、`minC_ratio 1.02`，但该模型不记合作/可信度损失，必须与 politics 的 CC/KC 门联合读，不能据此推荐。

**可执行序列：** 0–2 年建算力/能源/数据登记与直达账户，先修交付、AC≥.60；2–5 年建国民财富基金、买断定价/治理规则，τ≤.25–.35；5–15 年混合融资、θ 分期到 1（H≈10–15），债务≤.73、时滞≤1；15–20 年 τ 降到 .15–.20 或 0，全民/社会分红 μ≥.8、覆盖≥.9，公共基金绩效审计。

**同口径低摩擦终局：** `T_tax` A .775 / K 1.12 / Y .479；`T_equity` A .786 / K 2.60 / Y .756；`T_mixed` A .533 / K 2.78 / Y .784；`T_buyout` A .786 / K 2.62 / Y .759。低摩擦下 `T_equity≈T_buyout`，买断只是把 θ 从 0 走到 1 的成本显式化；`T_tax` 仍最压资本。

## 6. 一句话

**Phase 2 把“q 崩了所以 θ=1 必死”改写成：`θ=1` 的可行性 = 低移动性/全球协调 × 可信买断 × μ≥.8 交付 × 高治理效率 × 政治可信度；缺一项，base/high 就有一道门把路堵死。统一口径后还看出：全球协调只修 Ω 不修消费地板，`T_tax` 的消费失败是待遇上限设定——下一步（Phase 3）要在单一引擎里把这些门同时打开，算到 1 的可行路径集与最优路径。**
