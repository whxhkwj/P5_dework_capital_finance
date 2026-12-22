# P5 Phase 2 — Agent 3：资本流动 / 全球约束结构模型报告

日期：2026-12-23
模型：`soe_two_region_v1`（小型开放经济 + 两地区 H/F）
工作目录：`agents/p2_global/`
只读基线：Phase 1 冻结结果（`results/P5_panorama/`），未改 Phase1/P3/P4，未推 git，未写论文全文。

---

## 1. 模型要解决什么

Phase 1 用单国线性乘数 `flight_tau / flight_theta` 刻画资本外逃，没有资本存量、没有 relocation 决策、没有投资反馈。本模型替代该 reduced-form：

- 区分**移动 AI 资本** $K^M$（模型、软件、IP、可迁移算力设备）与**不可移动 AI 基础设施** $K^F$（数据中心、能源、土地、频谱、本地数据）；
- 资本配置由**净回报差、政策/产权风险溢价、迁移调整成本、本土附着**内生决定（logit 迁出概率），不直接乘 $q$；
- 比较四种制度情景：`unilateral`（单边开放、无协调）、`coordination`（全球最低税 + AI 算力/能源登记 + 信息交换 + 国际协议）、`fragmented`（有限区域俱乐部，只覆盖部分资本）、`capital_control`（单边资本管制，含效率损失与影子折扣）；
- **不预设全球协调必然存在**：协调是一个待评估的制度情景，不是模型默认前提。

## 2. 模型方程

### 2.1 生产（无劳动稳态，$L\to 0$，$cap\_inc\to Y$）

$$Y_t = Z\,K_t^{\alpha_K}D^{\alpha_D},\quad K_t=K^M_t+K^F_t,\quad \alpha_K=.60,\ \alpha_D=.40$$

$D=1$ 为固定基础设施/数据/能源/土地/频谱要素；$Z$ 标定 $Y_0=1$。基准资本/TFP 自主深化增速 $g_A$（档位 .10/.30/.60）。

- 移动资本边际回报 $r^M_t=\alpha_K Y_t/K_t$；
- 固定要素准租金 $r^F_t=\alpha_D Y_t/K^F_t$（不可逃，回报过低时加速耗损 $\delta_F=\delta+\zeta\max(0,\bar r-r^F)/\bar r$）。

### 2.2 净回报与配置（内生 relocation，替代 Phase1 线性 flight）

私人部门移动资本净回报：

- B 路（纯税）：$r^{net}_H=r^M(1-\tau)$；
- C 路（税后股权）：私人留存 $(1-\theta)(1-\tau)r^M$；
- 管制情景：再乘影子折扣 $(1-\lambda_{shadow})$；
- 外国低税环境：$r^{net}_F=r^M(1-\tau_F)$，$\tau_F=.15$。

迁出概率（logit）：

$$P_{exit}=\sigma\!\left(\beta_{reloc}\big[(r^{net}_F-r^{net}_H)+\rho_H-c_{reloc}-a_{home}\big]\right),\quad s=1-P_{exit}$$

- $\rho_H=\rho_0(\tau+\theta)$：政策/产权风险溢价；协调情景减半（协议保护产权）；
- $c_{reloc}$：迁移/调整成本；单边低、协调高；
- $a_{home}$：本土附着（既有数据、人员、合同、沉没资本）。

**分情景设定**：

| 情景 | 税基套利 | 风险溢价 | 迁移成本 | 征管 $q_{admin}$ | 其他 |
|---|---|---|---|---|---|
| unilateral | 开放：迁出资本可避税 | $\rho_0(\tau+\theta)$ | $c_{unil}$ | .95 | — |
| coordination | 关闭：迁出资本仍按居民/登记地纳税 + 最低税补足 | $\rho_0(\tau+\theta)/2$ | $c_{coord}$（高） | 1.0 | 算力/能源登记、信息交换 |
| fragmented | 俱乐部覆盖比例 $\phi=.5$：覆盖部分按协调，其余按单边 | 加权 | 加权 | 加权 | 未覆盖移动资本仍可避税 |
| capital_control | 管制截住大部分资本，仅漏出 $\epsilon_{ctrl}$ | $\rho_0(\tau+\theta)$ | — | .95 | 效率损失 $\lambda_{ctrl}$ 压低留存产出；影子折扣 $\lambda_{shadow}$ |

### 2.3 留存产出、公共索取与投资

留存资本 $K^{ret}=K^F+sK^M$；留存产出 $Y^{ret}=Z(K^{ret})^{\alpha_K}D^{\alpha_D}$（管制情景再乘 $(1-\lambda_{ctrl})$）。

公共索取（**税后股权口径，不重复索取**）：

$$A_t=\tau\,q_{admin}Y^{ret}_t+\theta(1-\tau)\,q_{admin}Y^{ret}_t(1-g_0\theta)$$

- $g_0\theta$：公共股权治理/代理损失；
- 私人留存 $R_{priv}=(1-\theta)(1-\tau)Y^{ret}$；私人投资 $I_{priv}=\iota_{priv}R_{priv}$；公共基金再投资 $I_{pub}=j_{pub}A_t$；
- 资本更新：$K^M_{t+1}=(1-\delta)K^M_t+I_t K^M_t/K_t+g_A K^M_t$，$K^F$ 同理（$\delta_F$）。

### 2.4 交付、账本与判据

- 社会分红账单 $TM_t=\eta_{TM}Y_t$，$\eta_{TM}=.4192$（由 Phase1 B 锚点 $\tau=.5,g_A=.3,\mu=.5,\Omega=1.1927,A/Y=.5$ 标定）；交付转化率 $\mu_{TM}=.50$，漏损=0（交付设计比较由 Agent 4 负责，本模型固定交付基准）。
- 预算恒等式：$spend_t=TM_t+g\_cost_t=A_t+deficit_t$；$B_{t+1}=B_t(1+i)+deficit_t$；$B_0=.685Y_0$；$dCap=.73$ 为 viability 债务门。
- $\Omega_t=A_t/TM_t$；消费 $C_t=(R_{priv}-I_{priv})+\mu_{TM}TM_t(1-leak)$；$Cmin=.30Y_0$；$minC=\min_t C_t/Cmin$。
- $q_{eff}=A_t/[(\tau+\theta(1-\tau))Y^{ret}_t]$（分母>0 时）。
- **viable**：无债务崩、无产业空心化（$s\ge .30$）、无崩溃（$s\ge .10$）、消费地板未破；
- **phase2_success**：viable 且 $\Omega_{min}\ge1$ 且账本闭合（$ledger\_gap\_max\le1e-8$）；
- 合法性/合作门代理指标 $L=.4s_{end}+.3\min(minC,1.5)/1.5+.3\max(0,1-B_{end}/dCap)$，$L\ge.60$ 通过。

## 3. 校准档位（spec §3.1 区间内，非精确估计）

| 参数 | low | base | high | 含义 |
|---|---:|---:|---:|---|
| $\rho_0$ 风险溢价 | .03 | .08 | .12 | 政策/产权不稳折价 |
| $\beta_{reloc}$ 迁移弹性 | .5 | 1.0 | 1.5 | 配置对回报差敏感度 |
| $c_{unil}/c_{coord}$ 迁移成本 | .02/.08 | .03/.10 | .04/.12 | 单边/协调情景 |
| $g_0$ 治理损失 | .05 | .15 | .25 | 公共股权代理/治理折价 |
| $g_{rate}$ 公共基金管理成本 | .05 | .10 | .15 | 占 $A$ 比例 |
| $\lambda_{ctrl}/\lambda_{shadow}/\epsilon_{ctrl}$ | .04/.03/.03 | .08/.05/.05 | .12/.08/.08 | 管制效率损失/影子折扣/漏出 |
| $j_{pub}$ 公共再投资率 | .35 | .50 | .60 | 公共基金留存收益再投资 |
| $\iota_{priv}$ 私人再投资率 | .50 | .60 | .70 | 私人留存收益再投资 |
| $\delta$ 折旧 | .06（区间 .04–.10） | | | 移动资本年折旧 |
| $m$ 移动份额 | .30 / .60 / .80 / .90 | | | 网格 |

## 4. 网格与输出清单

- 全网格：4 制度 × 4 $m$ × 3 $g_A$ × 3 档位 × 5 $\tau$ × 5 $\theta$ = **3600 条情景**，$T=30$ 年。
- `outputs/zoo_rows.csv`：A/B/C 路线对照（A 为 Phase1 冻结锚点引用；B 纯税；C 股权/混合/双重极限），schema 列名与 `shared/phase2_zoo_schema.csv` 完全一致。
- `outputs/model_grid.csv`：全网格 + 扩展列（$m$、留存份额、 relocated 回报、债务峰值、福利、KM/KF 期末）。
- `outputs/paths.csv`：base 档逐期路径（Y,K,I,C,minC,debt,θ,τ,Ω,治理成本,留存份额,税基,A）。
- `outputs/failures.csv`：非可行/非成功情景 + 边界/非单调记录。
- `figs/`：5 张图（可行性热力图、留存份额随 $m$、Ω/A-Y 沿政策网格、租金分解、成功率随 $m$）。
- `params.json`、`logs/run.log`、`SHA256SUMS.txt`、复跑脚本 `scripts/run_global_model.py` + `scripts/make_figures.py`。

## 5. 硬问题回答

### 5.1 完全资本流动 + 无协调下，$\theta=1$ 是否不可行？

**结论：在本模型里，单边无协调下 $\theta=1$ 不是算术上的绝对不可能，但不构成可行终局；首门是"税基被 relocation 侵蚀 + 国内消费地板击穿"，且移动份额越高越紧。**

base 档、$g_A=.30$，C 路 $\tau=0,\theta=1$ 角点：

| 制度 | $m$ | 留存移动资本 $s$ | 留存资本/总资本 | $\Omega_{min}$ | $A/Y$ | 首门 |
|---|---:|---:|---:|---:|---:|---|
| unilateral | .30 | .212 | .764 | 1.639 | .687 | capital_hollowing |
| unilateral | .60 | .147 | .488 | 1.253 | .525 | capital_hollowing |
| unilateral | .80 | .067 | .254 | 0.846 | .355 | capital_hollowing |
| unilateral | .90 | .014 | .113 | 0.520 | .218 | capital_hollowing |
| coordination | .30 | .565 | .869 | 1.864 | .782 | consumption_floor |
| coordination | .90 | .565 | .608 | 1.505 | .631 | consumption_floor |
| fragmented | .30 | .397 | .819 | 1.754 | .735 | consumption_floor |
| fragmented | .90 | .347 | .412 | 1.162 | .487 | consumption_floor |
| capital_control | .30 | .950 | .985 | 1.756 | .736 | consumption_floor |
| capital_control | .90 | .950 | .955 | 1.724 | .723 | consumption_floor |

读法：

1. **无协调、高移动份额下 $\theta=1$ 不可行**：$m=.8/.9$ 时单边留存移动资本只剩 .067/.014，留存资本/总资本 .254/.113，$\Omega=.846/.520<1$，税基被 relocation 掏空（capital_hollowing 门）。$m=.3$ 时单边 $\Omega=1.64$，但留存份额 .212 仍低于空心化阈值 .30；不可移动层托住了一部分税基。
2. 协调情景关闭税基套利后，留存份额稳定在 .565，$\Omega$ 1.51–1.86、$A/Y$ .63–.78；碎片化俱乐部只做到留存 .35–.40、$\Omega$ 1.16–1.75；管制把留存截到 .95，但有效率损失。
3. 本模型角点的**另一道国内约束是消费地板**：$\theta=1$ 时私人留存 $R_{priv}=0$，消费只靠社会分红；$\mu=.5$ 的分红转化（$.2096Y$）够不到 $.30Y$ 地板（$minC=.699$）。这与 Phase1 审计 §4.1 第 4 条一致：**提高 $\tau/\theta$ 不能提高 $\mu$**；融资工具与交付技术是两道独立的门。协调/管制角点首门即为地板，说明全球制度解决税基流动后，交付转化仍是独立瓶颈。

### 5.2 需要什么全球制度才能把税基留在国内？

模型内对比显示，单一工具不够，需要一揽子制度：

1. **全球最低税（top-up tax）**：迁出资本仍按母国/最低税率补足，关闭"迁到低税区避税"的套利渠道（对应 coordination 情景 $r^{net}_F-r^{net}_H=0$）。
2. **AI 算力/能源/基础设施登记**：可迁移算力与耗能主体可追踪、可登记，避免利润与税基通过 IP 转移定价外流。
3. **跨境信息交换与协议征管**：征管 $q_{admin}$ 从 .95 提到 1.0；风险溢价因产权受协议保护而减半。
4. **数据/本地租金征税权**：对不可移动的数据要素、本地频谱/土地租金确立来源地征税，这部分租金本来就不可逃（见 5.4）。
5. **居民/登记地征税原则**：资本随登记地而非物理选址纳税，使 relocation 不再等于避税。

**碎片化（fragmented）为什么不够**：俱乐部只覆盖 $\phi=.5$ 移动资本；未覆盖部分仍按单边避税，结果介于单边与协调之间（$m=.9$ 时 $\Omega=1.36$，低于协调 1.51）。有限区域协调不能闭合全球税基。

**资本管制的代价**：管制截住 95% 资本（留存资本 .955–.964），但有 $\lambda_{ctrl}$ 错配/影子经济/合规成本压低留存产出，并有影子折扣；它是防御性手段，不是协调替代品，且不解决治理与交付门。

### 5.3 AI 资本高度不可移动时，$\theta=1$ 可行域如何变化？

**可行域随不可移动份额上升而明显拓宽**：不可移动准租金无法逃离，税收/股权索取可以粘在本地。

- B 路 $\tau=1,\theta=0$（base, $g_A=.30$）：

| 制度 | $m=.30$ 留存资本 | $m=.90$ 留存资本 | $m=.30$ $\Omega$ | $m=.90$ $\Omega$ | $m=.30$ $A/Y$ | $m=.90$ $A/Y$ |
|---|---:|---:|---:|---:|---:|---:|
| unilateral | .776 | .138 | 1.946 | 0.690 | .816 | .289 |
| coordination | .869 | .608 | 2.193 | 1.770 | .919 | .742 |
| fragmented | .825 | .433 | 2.072 | 1.408 | .869 | .590 |
| capital_control | .985 | .955 | 2.066 | 2.028 | .866 | .850 |

- $m$ 从 .9 降到 .3：单边留存资本从 .138 升到 .776，$\Omega$ 从 .69 升到 1.95，$A/Y$ 从 .29 升到 .82；协调情景下 $m$ 的影响明显收窄（留存 .61–.87，$\Omega$ 1.77–2.19）。
- 含义：如果 AI 价值更多沉淀在不可移动层（本地数据中心、能源接入、土地、频谱、专用硬件、本地数据网络），单边高税/国有化的税基侵蚀显著放缓；反之，若价值集中在可迁移模型/软件/IP，没有协调就很难走到 $\theta=1$（$m=.9$ 单边 $\Omega<1$）。
- 注意：不可移动资本并非没有风险——回报过低时会被耗损/闲置（$\delta_F$ 上升），即 "stranded asset" 渠道；管制情景下不可移动层也承受错配损失。

### 5.4 哪些是不可移动租金，哪些是可逃资本

| 类别 | 构成 | 流动性 | 模型处理 |
|---|---|---|---|
| **不可移动租金（留存）** | 数据中心、能源接入与电力合同、土地、频谱、本地数据资产、专用硬件、本地客户/合规网络 | 物理滞留，不可 relocation；可被耗损/闲置/错配 | $K^F=(1-m)K_0$，准租金 $r^F$ 留在家门；折旧可加速 |
| **可逃资本（relocation）** | 训练好的模型权重、软件代码、IP/专利、可迁移算力设备、云端可调度实例 | 可跨境迁移，对税后回报差与风险溢价敏感 | $K^M=mK_0$，logit 决定迁出比例 $1-s$ |

图 `fig4_rent_decomposition.png` 给出 $\theta=1$ 时蓝（不可移动留存）/红（移动逃出）分解：单边/协调/碎片化情景下红色逃逸块随 $m$ 放大；管制情景红色几乎截住。

## 6. 失败、边界与非单调记录

全网格 3456 条非基准情景（剔除 144 条无政策参照行）：

- **phase2_success 通过 355 条（10.3%）**；viable 363 条（其余 8 条 viable 但 $\Omega_{min}<1$，记 fiscal_gap）。
- 按制度成功数：capital_control 132 / coordination 105 / fragmented 82 / unilateral 36。
- 按档位：low 215 / base 97 / high 43（共 1152/档）；摩擦越高可行域越窄。
- 按 $g_A$：.10 档 127 / .30 档 124 / .60 档 104；高 AI 增长略收紧财政余量。
- **首门分布**：consumption_floor 1888，debt 792，capital_hollowing 413，fiscal_gap 8，none 355。
- **非单调**：144 个制度×$m$×$g_A$×档位组别内，$\Omega_{min}$ 沿政策水平非单调；成功率集中在中间政策区间（$\tau/\theta\approx.5–.75$），$\tau=1$ 或 $\theta=1$ 角点普遍回落（悬崖）。边界与失败行全部保留在 `failures.csv`，未为迎合 $\theta=1$ 调参。
- 债务门：$B/Y$ 峰值超过 $dCap=.73$ 记 debt crash；本模型债务由 residual borrowing 闭合（见 §7），超限记入 `debt_max_over_GDP`，不隐藏缺口。

## 7. 会计闭合与账本自查

- 预算恒等式：$spend=A+deficit$，$B_{t+1}=B(1+i)+deficit$；公共索取 $A$ 只含 `tax_cap + equity_div`，无重复计入。
- **`ledger_gap_max = 0.0`（全部 ≤ 1e-8）**；未financed gap 恒为 0。
- $dCap=.73$ 是 viability 债务门，不是会计硬天花板；债务超限在 `debt_end_over_GDP / debt_max_over_GDP` 报告，不伪装成账本闭合。
- 口径说明：$\theta$ 为**税后资本收入**的公共股权份额；$T_{dual}$（$\tau=1,\theta=1$）只是 Phase1 会计极限对照，税后股权分红=0，**不是推荐终局**。
- $q_{eff}$ 分解：relocation 因子 $K^{ret}/K$、征管因子 $q_{admin}$、治理损失 $g_0\theta$ 分项可见，未合成黑盒乘数。

## 8. 与 Phase 1 基准（A 路）对照

A 行为 Phase1 冻结锚点引用（reduced-form `flight_tau/flight_theta`，诊断基准，**不作为 Phase2 结构结论**）：

| 锚点 | 制度 | $\Omega_{min}$ | minC | $A/Y$ | 备注 |
|---|---|---:|---:|---:|---|
| A κ=.5 | 外生可征用比例 | 1.227 | .3075 | .50 | P4 兼容诊断 |
| B τ=.5 | 资本收入税 | 1.193 | .3075 | .50 | 线性 flight_tau |
| C τ=.5 θ=.5 | 税+股权 | 1.789 | .3075 | .75 | flight 线性相加 |
| B τ=1 | 纯税角点 | 2.223 | .3075 | 1.00 | q 乘数假设下闭合 |
| C τ=1 θ=1 | 会计极限 | 2.223 | .3075 | 1.00 | 税后股权分红=0 |
| C τ=0 θ=1 | 纯股权角点 | 2.559 | .3075 | 1.00 | q 乘数假设下闭合 |
| A μ=.30 | 低交付转化 | 1.227 | .1775 | .50 | 消费地板击穿 |

对照要点：Phase1 在 $q=1$ 假设下角点账本闭合（$A/Y=1$）；本结构模型中，即使协调/管制，角点 $A/Y$ 也只到 .63–.92，因为 relocation 侵蚀、治理损失与再投资分流了公共索取；$\theta=1$ 的脆度在结构模型里主要来自**税基流动（空心化）与交付地板**，而非两个线性 flight 乘数相加（审计 §2、§3 已指出后者是设定产物）。

## 9. 局限与扩展接口

1. 投资方程为留存收益再投资简化；q 理论投资、资本存量反馈与 AI 资本折旧细化由 `p2_capital` 承接。
2. 交付设计（universal/NIT/公共品/漏损/覆盖）由 `p2_delivery` 比较；本模型 $\mu=.5$ 固定，角点地板结果对 $\mu$ 敏感。
3. 过渡路径、补偿可信度、政治合法性门由 `p2_politics` 承接；本模型政策为稳态常数，未含 phase-in 时序。
4. 协调情景为制度理想化设定；现实中最低税覆盖面、算力登记技术可行性、数据税征管能力均为情景参数，区间见 `params.json`，未假装精确估计。
5. 若需扩展：全球公共投资效率内生、转移定价/IP 回路、多区域俱乐部重叠、不可移动要素耗损路径，应先写 `Phase2_extension_notes.md`，不静默改参数。
6. 字段口径：`inflation_max=NA`（本模型不含通胀/铸币税通道）；`coverage_end=NA`（覆盖率由 `p2_delivery` 交付设计给出）；`q_effective` 仅在分母 $(\tau+\theta(1-\tau))Y^{ret}>0$ 时计算，无政策参照行记 NA。

## 10. 复跑

```bash
cd agents/p2_global
python3 scripts/run_global_model.py    # 生成 outputs/*.csv, params.json, logs/run.log
python3 scripts/make_figures.py         # 生成 figs/*.png
# 校验：SHA256SUMS.txt 由运行流程写入；可用 sha256sum -c SHA256SUMS.txt 复核
```
