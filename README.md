# 💰 PromptLedger

**LLM API 调用级成本归因与自动优化引擎**

在下个月 OpenAI/Anthropic 账单再翻倍之前，精确定位每一条烧钱 Prompt。

## 🚀 Quick Start

```bash
pip install -r requirements.txt

# 记录 API 调用
python cli.py record --model gpt-4o --prompt "Summarize this article" --tokens-in 500 --tokens-out 200 --team backend

# 导入已有日志
python cli.py import calls.jsonl

# 查看成本归因
python cli.py cost-by-team
python cli.py cost-by-model

# 发现优化机会
python cli.py duplicates    # 可缓存的重复调用
python cli.py downgrades    # 可降级的昂贵请求
python cli.py report        # 完整节省报告
```

## 📊 为什么值得付费

| 痛点 | 没有 PromptLedger | 有 PromptLedger |
|------|-------------------|------------------|
| 月账单 $5,000 不知花在哪 | 猜测 | 按团队/模型/Prompt 精确到分 |
| 30% 重复 Prompt | 每次都付费 | 自动检测，语义缓存节省 |
| 简单任务用 GPT-4 | $10/M tokens | 自动建议降级到 $0.15/M |
| 月底账单震惊 | 被动挨打 | 实时归因，提前预警 |

> 典型客户月省 **20-40%** LLM 开支。$500/月账单省 $150，工具月费 $99，**第一个月就回本**。

## 💰 Pricing

| 功能 | Free | Pro $99/月 | Enterprise $499/月 |
|------|------|-----------|--------------------|
| 调用记录 & 成本归因 | ✅ 1,000条/月 | ✅ 无限 | ✅ 无限 |
| 按团队/模型分析 | ✅ | ✅ | ✅ |
| 重复 Prompt 检测 | 3次/天 | ✅ 无限 | ✅ 无限 |
| 模型降级推荐 | 3次/天 | ✅ 无限 | ✅ 无限 |
| 节省报告导出 | ❌ | ✅ | ✅ |
| JSONL 批量导入 | ❌ | ✅ | ✅ |
| Slack/Webhook 告警 | ❌ | ❌ | ✅ |
| SSO & 审计日志 | ❌ | ❌ | ✅ |
| SLA & 专属支持 | ❌ | ❌ | ✅ |

## 🏗️ 支持的模型定价

GPT-4o, GPT-4o-mini, GPT-4-turbo, GPT-3.5-turbo, Claude 3.5 Sonnet, Claude 3 Haiku, Claude 3 Opus — 持续更新中。

## SDK 集成 (Python)

```python
from promptledger import PromptLedger

ledger = PromptLedger("my_project.duckdb")
ledger.record(model="gpt-4o", prompt="...", tokens_in=500, tokens_out=200, team="backend")
print(ledger.savings_report())
```

## License

BSL 1.1 — 免费用于内部，商业分发需授权。
