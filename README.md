# WT Live Analytics
CUoRI 的公开涂装与账号指标追踪。历史手动核验样本已录入，10 点的记录为近似时间，不应用于精确小时增长计算。

## 启动
1. 将所有文件（包含隐藏的 .github 目录）上传至 main 分支。
2. Actions → WT Live collection → Run workflow，首次勾选 all_posts。
3. 检查日志和 data/latest.json。只有实际验证到的数值才写入有效记录，NA 是缺失值。
4. Settings → Pages → Deploy from a branch → main /docs。页面从 docs/latest.json 加载数据。
5. 每小时第 7 分钟计划执行；新作 ID 写入 config.json 的 hourly_post_ids，旧帖每日采集一次，账号每次运行采样。可手动全量采样。

## 数据覆盖与限制
- 自动尝试在作者公开主页切换 all the time，滚动并从作者帖子卡片发现 ID；如果公开页面缺少帖子，记录 discovery_incomplete，不声称已覆盖 27 帖。手动将确认的 ID 加入 config.json 的 aliases 后下次会补采。
- 目标站点可能限制云端访问；遇 403/429/503 或验证页时停止该次访问，不绕过。公开网站的访问条款、平台计数口径及采样对浏览量的潜在影响需进一步核实。
- 新作与旧作的采样密度不同，调节 legacy_interval_hours 可以改变频率。
- 不推算过去缺失的小时记录，不将 JS 初始全零占位识别成有效数字。
- 本地测试：pip install -r requirements.txt; python -m playwright install chromium; python -m unittest discover -s tests; python scripts/collector.py --all
- 解析器单元测试通过，但未在 GitHub 托管 Runner 上验证目标页面实际 DOM 或网络可达性。首次运行必须检查。
- GitHub Actions 工作流需 contents: write 才能写数据。默认分支 main。
