# FortuneCode

基于 TuShare 的 A 股“收盘后板块 + 个股”筛选脚手架，当前版本实现：

1. 获取某交易日涨幅排名前 N 的板块（默认 3）。
2. 获取每个板块中涨幅排名前 N 的股票（默认 3）。
3. 筛选逻辑可插拔，便于后续替换为均线、MACD、成交量、拉升后回调等规则。

## 快速开始

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
export TUSHARE_TOKEN=你的token
python -m fortunecode.main
```

可选参数：

```bash
python -m fortunecode.main --trade-date 20260102
python -m fortunecode.main --sector-type N
```

也可用环境变量配置板块类型（默认 `I`，行业板块）：

```bash
export SECTOR_TYPE=I
```

## 日线选股（新策略，真实 TuShare 数据）

```bash
python -m fortunecode.daily_selector.run_live \
  --sector-type I \
  --lookback-days 10 \
  --top-k 3 \
  --top-m 3 \
  --top-j 10 \
  --end-date 20260311
```

结果会输出到 `outputs/daily_selector/`：

- `sector_scores.csv`
- `stock_scores.csv`
- `final_picks.csv`

## 强势板块可视化（K线 + 均线）

```bash
python -m fortunecode.daily_selector.plot_live \
  --sector-type I \
  --top-k 3 \
  --lookback-days 10 \
  --plot-history-days 40 \
  --end-date 20260311
```

输出目录 `outputs/daily_selector/plots/` 包含：

- `strong_pool_summary.csv`（最近 N 天强势板块集合、进入日期、最新涨跌幅）
- 每个板块一张 `png` 图（K线 + MA5/MA10 + 日期 + 涨跌幅 + 板块名代码）

## 项目结构

- `src/fortunecode/tushare_client.py`：TuShare 数据网关，统一封装 API。
- `src/fortunecode/service.py`：核心编排服务（板块排名 + 板块内个股排名）。
- `src/fortunecode/ranking/filters.py`：可替换筛选策略（默认按涨跌幅，可扩展 MA/MACD）。
- `src/fortunecode/main.py`：CLI 入口。
- `tests/test_service.py`：不依赖真实 TuShare 的核心逻辑单元测试。

## 如何扩展你的筛选条件

### 1) 替换“板块筛选器”
默认是 `TopByColumn(column="pct_change")`。
你可以改为：

- 板块成交量放大后再排序；
- 仅保留满足均线多头的板块；
- 叠加你定义的“拉升后调整”特征。

### 2) 替换“个股筛选器”
默认是 `TopByColumn(column="pct_chg")`。
你可以把 `stock_selector` 换成任何 `Callable[[pd.DataFrame], pd.DataFrame]`。

### 3) 指标函数
`filters.py` 里预留了：

- `AboveMovingAverage(window=20)`
- `add_macd(...)`

可直接复用或继续加 RSI、布林带、量价背离等函数。

## TuShare 权限/费用档位说明（本次整理）

> 你的需求涉及“板块行情 + 板块成分 + 日线行情”。按 TuShare 常见接口组合通常会用到：
>
> - `ths_daily`（同花顺板块日线）
> - `ths_member`（同花顺板块成分）
> - `daily`（A 股日线）

其中 `daily` 一般较低积分即可使用，但 `ths_*` 系列通常要求更高积分档（社区经验普遍为 **5000 积分档及以上**）。

⚠️ 当前环境无法直接访问 TuShare 官网文档页面（网络 403），因此没法在本次执行中在线核对“最新积分→人民币价格映射”。
建议你登录 TuShare 官网个人中心查看最新“积分/会员价格表”，重点确认 `ths_daily`、`ths_member` 两个接口的积分门槛。

## 下一版本建议（你提到的方向）

- 自动化测试：补充更多策略测试、回测样例测试；
- 可视化：输出到 Streamlit 或 Plotly Dash；
- 部署：提供 Dockerfile + `docker compose`；
- 持续集成：增加 GitHub Actions（lint + test + build）；
- 持续交付：打包并自动发布到你的服务器或云函数。
