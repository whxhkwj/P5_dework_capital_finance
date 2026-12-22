# P5 Phase 2 — Agent 1：内生 AI 资本、投资与税基模型 · 报告

日期：2026-12-23
工作目录：`/home/user/p2_work/P5_work_20261222/phase2_20261223/agents/p2_capital/`
只读输入：`P5_phase2_spec.md`、`P5_phase1_audit.md`、`shared/phase2_contract.md`、`shared/phase2_zoo_schema.csv`；Phase 1 冻结结果仅作对照，未改动 Phase1/P4/P3，未推 git，未写论文。

---

## 1. 模型定位

替代 Phase 1 的三处 reduced-form：`g_eff` 外生、`q` 外生乘数、`flight_tau/flight_theta` 线性外逃。本模型从**资本存量—净回报—投资—国内配置**内生推导资本存量、投资、产出、税基与征收率，不再使用 Phase 1 线性 flight/erosion 乘数作为主模型。

P5 硬设定保留：`sCap=0, ES=EW=0, trans_share=1`；无劳动稳态 `cap_inc→Y`；`Cmin=0.30`；`Ω=A_avail/B_net`。

### 1.1 状态变量
- `K^M_t`：移动 AI 资本（模型/软件/IP/可迁移算力），可 relocation；
- `K^F_t`：不可移动基础设施（数据中心/能源/土地/频谱/本地数据）；
- `D`：固定因子（数据/土地/频谱），基准固定为 1；
- `Rstock_t`：已外迁的移动资本存量；`Mtot_t=K^M_t+Rstock_t`；`hshare_t=K^M_t/Mtot_t` 为国内份额。

### 1.2 生产（CRTS）
```
Y_t = Z_t (K^M_t)^{aM} (K^F_t)^{aF} D^{aD},   aM+aF+aD=1
Z_t = Z0·(1+gA)·(1+gZ)^t,  gZ=0.02（慢技术漂移）
```
`gA` 是自动化**档位水平**（低/中/高 adoption regime），移入生产系数；不按年复利，避免高 gA 造成虚假 GDP 膨胀（理由见 §5.3）。

### 1.3 回报、投资与 Relocation
- 总资本毛回报：`r̄_t = (aM+aF) Y_t / K_t`，`K_t=K^M_t+K^F_t`。
- 税后/股权后私人净回报：
  ```
  q_gov_t = 1 - gov_loss·θ_t
  r_net_t = r̄_t (1-τ_t)(1-θ_t) q_gov_t
  ```
- 投资（储蓄率锚定 Y，对超额净回报反应；总投资不低于折旧下限）：
  ```
  excess_t = (r_net_t - ρ)/ρ
  i_rate_t = clip( s0 + s_r·excess_t , i_floor_t , 0.45 )
  i_floor_t = δ K_t/Y_t        # 维持性投资下限
  I_t = i_rate_t Y_t
  ```
- Relocation（存量调整，非按当期存量反复扣减）：
  ```
  ρ*_t = clip( m·σ_reloc·max(0, r_star - r_net_t)/r_star , 0, m )
  R_des_t = ρ*_t Mtot_t
  reloc_out_t = max(0, λ_reloc·(R_des_t - Rstock_t))
  ```
- 资本递推：
  ```
  K^M_{t+1} = max(0, (1-δ)K^M_t + I^M_t - reloc_out_t)
  K^F_{t+1} = max(0, (1-δ)K^F_t + I^F_t)
  Rstock_{t+1} = Rstock_t + reloc_out_t
  ```

### 1.4 税基与 q 三分项（不合成黑盒）
- 国内留存资本收入：`Pi_dom_t = Y_t·(K^F_t+K^M_t)/(K^F_t+Mtot_t)`（不可移动全留存，移动按 hshare 留存）。
- `q_admin_t`：征管/登记能力（情景固定率，**不是** Phase 1 erosion 线性函数）；
- `q_reloc_t`：国内留存资本份额（由 m、净回报差、σ、λ 内生）；
- `q_gov_t`：公共股权治理效率因子 `1-gov_loss·θ`。
- 征收分解：`q_effective_t = q_admin_t · q_reloc_t · q_gov_t`。

### 1.5 公共索取与口径（不重复索取）
本模型 `θ` 定义为**税后利润**的公共股权份额（与 Phase 1 一致）：
```
tax_cap_t  = τ_t · q_admin_t · Pi_dom_t
equity_div_t = θ_t(1-τ_t) · q_admin_t · q_gov_t · Pi_dom_t
            # Pi_dom 已含国内留存份额，股权分红不再重复乘 q_reloc
gcost_t    = gov_loss·θ_t · equity_div_t      # 治理效率损耗，单列
```
- 公共收入 `R_pub_t = tax_cap_t + equity_div_t - gcost_t`；
- 公共/私人分别为各自份额投资出资：`I_pub=θ I`、`I_priv=(1-θ)I`；不足记 `pub_inv_gap`/`priv_cash_gap`（公共投资缺口由 Agent 2/5 债务与补偿模块主跑）；
- 可用于转移的公共资源：`A_avail_t = R_pub_t - I_pub_t`；
- 转移 entitlement（全民 flat，`w=LS=1`）：`TM_ent=0.30`；实发 `TM_t=min(TM_ent, max(0,A_avail_t))`；
- `Ω_t = A_avail_t/TM_ent`；`C_t = C_priv_t + μ·TM_t`，`μ=0.50`（交付技术由 Agent 4 主跑变体，本模型固定基准并报敏感性）。

**T_dual（τ=1, θ=1）口径**：在税后股权定义下 `equity_div=0`，`A_t=tax_cap_t`，会计上与 `T_tax` 等价；它只是 Phase 1 会计极限对照，**不是推荐终局**。若把 θ 解释为税前利润份额，则不得再叠加 `τ·Pi`（否则重复索取）。

---

## 2. 校准三档（spec §3.1；区间来自规范，不假装精确估计）

| 参数 | low（有利私人资本/低治理成本） | base | high（高摩擦） | 区间与理由 |
|---|---:|---:|---:|---|
| `δ` 折旧年率 | 0.04 | 0.07 | 0.10 | spec §2.1 区间 .04–.10 |
| `m` 移动资本份额 | 0.30 | 0.50 | 0.70 | spec §3.1 .3–.9；移动=模型/软件/IP/可迁移算力 |
| `σ_reloc` 外逃弹性/逆调整成本 | 0.50 | 1.00 | 1.50 | spec 0–2 |
| `λ_reloc` 外迁存量调整速度 | 0.20 | 0.30 | 0.50 | 0–1；越大外迁趋同越快 |
| `gov_loss` 公共股权治理损失 | 0.10 | 0.20 | 0.30 | spec 0–.30；委托代理/公共投资折价情景 |
| `aM/aF/aD` 产出弹性 | .35/.35/.30 | .35/.35/.30 | .35/.35/.30 | CRTS=1；D 为固定因子 |
| `s0` 基准投资/产出率 | 0.18 | 0.21 | 0.24 | 锚定折旧+稳态资本深化 |
| `s_r` 投资率对超额回报反应 | 0.40 | 0.60 | 0.80 | 调整成本逆系数 |
| `q_admin` 征管/登记率 | 0.98 | 0.95 | 0.90 | 情景能力，非 erosion 线性函数 |
| `ρ` 私人贴现/要求回报 | 0.06 | 0.06 | 0.06 | 基准设定 |
| `r_star` 境外替代净回报 | 0.08 | 0.08 | 0.08 | 高于国内要求回报，构成外逃诱因 |
| `K0/Y0` 初始资本产出比 | 2.5 | 2.5 | 2.5 | AI 富裕经济的 stylized 锚点 |

网格：`τ^K ∈ {0,.25,.5,.75,1}`、`θ ∈ {0,.25,.5,.75,1}`、`gA ∈ {.10,.30,.60}`、三档校准；结构运行 234 条（225 全网格 + 9 条 D 路买断映射），`T=40` 期。

**新增参数敏感性**：`m`、`σ_reloc`、`gov_loss`、`s_r` 是结果主要敏感方向；low 档无 capital_flow 门，high 档 capital_flow 门最多（见 §4）。`q_admin` 只平移征收水平，不改变投资/外逃方向。

---

## 3. 会计闭合与 ledger

- 恒等式按构造闭合：公共收入 = 转移 + 公共再投资 + 治理损耗（`gcost` 为效率损耗行，不隐藏为债务）。
- `ledger_gap_max`：账面预算恒等式残差，**全部主表 = 0.0 ≤ 1e-8**（见 `outputs/zoo_rows.csv`、`model_grid.csv`）。
- `transfer_shortfall_max`：entitlement 未被公共资源满足的部分，是**需求/可行性缺口**，记入 `failures.csv`，不计入 ledger 残差；本模型不开赤字，债务缺口移交 Agent 2/5。
- `debt_end/GDP=0`、`inflation_max=0`：本模型不含债务动态与名义块；`legitimacy_pass=NA`（Agent 5 主跑）。

---

## 4. 网格结果概览

结构运行 234 条：`phase2_success=72`，`viable=44`。

| 绑定门 | 条数 | 含义 |
|---|---:|---|
| none（无绑定） | 69 | Ω≥1、minC≥Cmin、未触发资本/税基/治理/投资门 |
| consumption（消费地板） | 74 | 转移/私人消费跌破 0.30 |
| capital_flow（资本流动） | 63 | 国内份额 hshare<0.60，移动资本外迁 |
| governance（治理损失） | 28 | 公共股权治理损耗/GDP>5% |

**gA 敏感性**（全部校准合并）：

| gA | 运行 | success | 中位 Y_end_index | 中位 A_end/GDP |
|---:|---:|---:|---:|---:|
| .10 | 78 | 19 | 0.225 | 0.594 |
| .30 | 78 | 24 | 0.236 | 0.599 |
| .60 | 78 | 29 | 0.252 | 0.600 |

gA 越高，产出与公共资源越充裕，成功率上升；但高 gA 不消除资本流动/治理门。

**角点（τ=1 或 θ=1）**：90 条，仅 16 条 success；门分布 capital_flow 60、consumption 21、governance 9。

### 4.1 规范终局同口径对照（base, gA=.30）

| 终局 | τ | θ | K/Y | I/Y | Y_end_index | tax_base/Y | q_eff | A_end/GDP | Ω_min | minC | 首门 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| T_tax | 1.00 | 0.00 | 0.85 | 0.059 | 0.047 | 0.750 | 0.713 | 0.713 | 2.939 | 0.150 | capital_flow |
| T_equity | 0.00 | 1.00 | 0.85 | 0.059 | 0.047 | 0.750 | 0.570 | 0.570 | 1.432 | 0.373 | capital_flow |
| T_mixed | 0.50 | 0.50 | 2.24 | 0.313 | 0.516 | 0.977 | 0.897 | 0.673 | 2.257 | 0.276 | consumption |
| T_dual | 1.00 | 1.00 | 0.85 | 0.059 | 0.047 | 0.750 | 0.713 | 0.713 | 2.490 | 0.196 | capital_flow |

（对照：T_mixed 低强度 (.25,.25) 为 none 门，K/Y=2.97、I/Y=.450、Yidx=1.000、Ω=1.405、minC=0.483。）

### 4.2 D 路买断映射（税融资 10 年线性爬坡到 θ=1，τ=.25 保留；买断溢价/过渡债务/补偿可信度由 Agent 2 主跑）

| 校准 | gA | Ω_min | minC | A_end/GDP | Y_end_index | 首门 |
|---|---:|---:|---:|---:|---:|---|
| low | .10 | 1.127 | 0.381 | 0.866 | 0.102 | governance |
| low | .30 | 1.361 | 0.469 | 0.866 | 0.087 | governance |
| low | .60 | 1.728 | 0.638 | 0.866 | 0.072 | governance |
| base | .10 | 1.062 | 0.454 | 0.606 | 0.111 | capital_flow |
| base | .30 | 1.283 | 0.556 | 0.606 | 0.094 | capital_flow |
| base | .60 | 1.630 | 0.650 | 0.606 | 0.077 | capital_flow |
| high | .10 | 0.617 | 0.324 | 0.356 | 0.120 | capital_flow |
| high | .30 | 0.960 | 0.460 | 0.356 | 0.098 | capital_flow |
| high | .60 | 1.494 | 0.640 | 0.356 | 0.080 | capital_flow |

---

## 5. 硬问题回答（spec §3.2）

### 5.1 无劳动稳态下 `A_end/GDP=1` 是否仍闭合？

**作为会计恒等式闭合；作为行为结果不自动闭合。**

- 恒等式：无劳动 `cap_inc=Y`。若 `q_admin=q_reloc=q_gov=1` 且无外迁，`T_tax`（τ=1,θ=0）有 `A=tax_cap=Y`，故 `A_end/GDP=1`；`T_equity`（τ=0,θ=1）有 `A=equity_div=Y`，同样 `A/GDP=1`。该闭合不依赖投资/增长行为，是定义结果。
- 结构运行中摩擦一旦绑定，`A/Y = [τ+θ(1-τ)]·q_eff·dom_w < 1`：base 角点 `A/Y` 仅 .570–.713，缺口来自征管率、国内份额（relocation）与治理损耗，**不是**把税率/股权份额拉满就能自动回到 1。
- `T_dual` 在税后股权口径下 `equity_div=0`，`A/Y` 与 `T_tax` 相同（.713）；它不产生第二次索取，也不额外提高公共收入。

**结论**：`A/GDP=1` 是“征收完全 + 资本不退出 + 治理无损耗”条件下的恒等式极限；本模型显示单边把 τ 或 θ 打到 1 会同时压低投资、抬高外迁、放大治理损失，闭合条件并不满足。

### 5.2 τ/θ→1 时资本存量、投资、GDP、税基、消费路径

以 base、gA=.30 规范终局为准（图 `fig3_paths_omega_consumption.png`）：

- **资本存量**：从基准 K/Y≈2.5–3.0 降至角点 0.85；移动资本国内份额 hshare 降到约 0.50（base m=.5, σ=1）。不可移动资本维持折旧水平，移动资本外迁/停滞。
- **投资**：I/Y 从 .45（封顶）降至 .059，只剩维持性投资；净回报降到贴现率以下后，私人新增投资停止。公共部门再投资在本模型只维持折旧下限，资本形成的扩张部分属 Agent 2 公共投资模块。
- **GDP / 产出指数**：Y_end_index 相对同模型无税无股权基准，角点降到 0.047；中等混合 (.5,.5) 为 0.516；低强度 (.25,.25) 保持 1.000。产出损失沿 τ/θ 非单调区间内总体递减。
- **税基**：tax_base/Y 随国内份额收缩，角点约 0.75；税基下降同时来自资本存量停滞与移动资本外迁，而非单一乘数。
- **消费**：T_tax minC=0.150、T_dual=0.196，跌破 Cmin=0.30；T_equity=0.373 勉强在地板之上；T_mixed (.5,.5)=0.276 略破地板。消费失败主要是**私人再分配收入枯竭 + 转移 entitlement 有限**，与融资工具（税 vs 股权）关系次之。

### 5.3 四种终局同口径比较：哪些是真约束？

| 终局 | 主要压力渠道 | 是否真约束（本模型证据） |
|---|---|---|
| T_tax（τ=1,θ=0） | 资本流动：私人净回报归零，移动资本外迁；投资停滞；税基随国内份额收缩 | **真约束（资本流动 + 投资）**：Ω 不低（2.94）但消费破地板、K/Y 与 Yidx 坍缩；税本身不直接摧毁消费，而是经回报—投资—外迁传导。 |
| T_equity（τ=0,θ=1） | 治理损失 + 资本流动：公共股权治理折价压低净回报；私人退出/外迁 | **真约束（治理 + 资本流动）**：q_eff=.570 低于 T_tax；minC=0.373 靠公共分红维持；治理损耗/GDP≈.114。若公共投资效率改善（gov_loss 下修），此路压力可缓解。 |
| T_mixed（τ,θ∈(0,1)） | 消费地板为主，投资/税基次之 | **部分真约束**：低强度 (.25,.25) 可行；(.5,.5) 消费略破地板，K/Y=2.24、Yidx=.516，未发生资本外逃；瓶颈在交付/分配而非资本存量。 |
| T_dual（τ=1,θ=1） | 与 T_tax 同口径 | **乘数假象成分**：税后股权口径下股权分红=0，结果与 T_tax 会计等价；Phase 1 把 flight_tau/flight_theta 相加造成的“双重打满最脆”在本模型不成立——两条工具经同一回报/配置模块作用，不叠加线性外逃。 |

**失败门归类（90 条角点）**：capital_flow 60、consumption 21、governance 9。即：
1. **资本流动是角点首要真约束**：单边高税/高股权在开放环境下触发移动资本外迁，压缩国内税基；
2. **消费地板是独立真约束**：即便 Ω>1（T_tax Ω=2.94），私人收入枯竭 + 转移有限仍破地板——对应交付模块（Agent 4）的 NIT/全民分红/桥接问题；
3. **治理损失是 θ 路线的真成本**：随 θ 上升，公共资本回报与治理折价放大，需公共投资效率/治理机制对冲；
4. **投资停滞是中间传导变量**：净回报下降 → 新增投资停止 → 未来税基下降，反馈链条在本模型内生；Phase 1 仅靠线性 `eta` 增长拖累，缺少存量反馈。

### 5.4 Phase 1“θ=1 同时 τ=1 最脆”是制度还是乘数假象？

部分是乘数假象（审计 §2、§4.2）：Phase 1 将 `flight_tau` 与 `flight_theta` 相加进同一 q，把两种工具的外逃线性叠加；本模型让 τ、θ 通过同一净回报—投资—relocation 模块产生结果，**不重复索取、不叠加线性外逃**。证据：T_dual 与 T_tax 在 A/Y、q_eff、K/Y 上同值（§4.1），并未出现“复合外逃”额外崩塌。

但并非全是假象：θ=1 路线确有真实治理/公共投资效率成本（governance 门 28 条、T_equity 治理损耗 .114/GDP）；τ=1 路线确有真实资本流动与投资停滞成本。制度差异在**渠道**（税基外逃 vs 治理折价），不在 Phase 1 式的线性乘数相加。

### 5.5 若 θ=1 仍不可行，卡在哪、需要什么新机制？

本模型角点可行域很窄（90 条角点仅 16 success）。首门依次为：
1. **资本流动/全球协调**（capital_flow 60）：单边高 τ/θ 引发移动资本外迁；需要全球最低税、AI 算力/能源登记、信息交换或资本管制等制度（Agent 3 主跑）。不可移动占比越高（m 低），θ=1 可行域越大——low 档无 capital_flow 门。
2. **公共投资/治理效率**（governance 27）：100% 公共所有后的委托代理、公共资本回报；需要公共基金治理、内部化 AI 外部性、提高公共投资效率（Agent 2 主跑）。
3. **交付/分配能力**（consumption 72）：融资充足不等于消费达标；需要 NIT、全民社会分红、分阶段桥接（Agent 4 主跑）。
4. **过渡债务与补偿可信度**：本模型未开赤字；买断到 θ=1 的补偿、债务峰值、合法性由 Agent 2/5 主跑。

---

## 6. Route A/B/C 对照

- **Route A（Phase 1 冻结基准，外生 q/flight 乘数；仅需求对照，不作 Phase 2 结构结论）**，来自 `results/P5_panorama/key_numbers.json` 冻结 anchors：

| anchor | 路线 | τ | θ | Ω_min | A_end/GDP | phase2_success |
|---|---:|---:|---:|---:|---:|---|
| A_existing_kappa0.5_gA0.3_mu0.5 | A | 0 | 0 | 1.227 | 0.50 | True |
| B_existing_tau0.5_gA0.3_mu0.5 | B | 0.5 | 0 | 1.193 | 0.50 | True |
| C_existing_tau0.5_theta0.5_gA0.3_mu0.5 | C | 0.5 | 0.5 | 1.789 | 0.75 | True |
| B_corner_tau1_gA0.3_mu0.5 | B | 1.0 | 0 | 2.223 | 1.00 | True |
| C_corner_tau0_theta1_gA0.3_mu0.5 | C | 0.0 | 1.0 | 2.559 | 1.00 | True |
| C_corner_tau1_theta1_gA0.3_mu0.5 | C | 1.0 | 1.0 | 2.223 | 1.00 | True |

- **Route B（资本收入税为主，θ=0）**：本模型内生资本/投资/税基；角点压力首门为 capital_flow，Ω 不低但消费破地板。
- **Route C（公共股权/税+股权，θ>0）**：含纯股权 T_equity 与混合 T_mixed；首门在治理/资本流动/消费之间分化；低强度混合最稳。
- **Route D（税融资买断映射）**：见 §4.2；买断成本、过渡债务、补偿可信度由 Agent 2 主跑，本模型只给资本—税基侧映射。

Route A 与结构结果不可直接比数值：A 的 q 是外生乘数，结构模型 q 由存量/配置/治理内生；A 仅标定需求侧基准与 Phase 1 诊断口径。

---

## 7. 局限与未决

1. **校准为 stylized 情景**：参数区间来自 spec，未做经验估计；`K0/Y0`、`ρ`、`r_star` 为锚点设定，结论对 `m`、`σ_reloc`、`gov_loss`、`s_r` 最敏感。
2. **公共资本形成简化**：公共部门再投资只维持折旧下限；公共投资挤出/挤入、公共基金回报扩张由 Agent 2 模块主跑。
3. **交付技术固定 μ=.50**：μ、漏损、覆盖率、NIT/全民分红变体由 Agent 4 主跑；本模型 consumption 门仅作资本—税基侧投影。
4. **债务/名义块缺失**：`debt_end/GDP=0`、`inflation_max=0`；过渡赤字、利息、通胀铸币税不在本模型。
5. **合法性/政治可行性**：`legitimacy_pass=NA`；补偿可信度、社会稳定、资本所有者接受度由 Agent 5 主跑。
6. **Relocation 为单国简化**：两地区/协调/碎片化/资本管制情景由 Agent 3 主跑；本模型 `r_star` 外生。

---

## 8. 交付文件与复跑

```
outputs/zoo_rows.csv      # 严格 schema 列名；A/B/C/D 对照 + 结构行
outputs/model_grid.csv    # 全网格 + 诊断列（q_reloc_end/q_gov_end/s_out_end/投资缺口等）
outputs/paths.csv         # 规范终局代表路径时间序列（Y,K,I,C,Ω,治理,relocation…）
outputs/failures.csv      # 失败/边界/角点/非单调保留，含 failure_reason
figs/fig1_capital_investment.png   # 期末 K/Y、I/Y 对 τ、θ（三档校准）
figs/fig2_q_decomposition.png      # q_admin/q_reloc/q_gov/q_effective 分终局分解
figs/fig3_paths_omega_consumption.png # Ω 与 C 路径（四终局）
figs/fig4_y_index_heatmap.png      # Y_end_index 对 τ×θ 热力图
logs/run.log               # 运行日志与关键终局打印
params.json                # 校准、网格、会计口径、参数区间/理由
SHA256SUMS.txt             # 上述产物校验和
scripts/p2_capital_model.py # 可复跑脚本（无外部数据依赖）
```

复跑：`python3 scripts/p2_capital_model.py`（Python 3.12，numpy/pandas/matplotlib）。
校验：`ledger_gap_max` 全部为 0.0（≤1e-8）；`phase2_success`/`viable` 逐行给出；失败行未删除。
