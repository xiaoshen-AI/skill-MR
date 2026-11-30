# 自动化执行记录：GitHub 热门项目商机日报

## 关键环境事实（后续复用）
- 网络时通时不通：2026-11-30 12:43 本次 `python fetch_trending.py` 直连成功（HTML 602144 字符、解析 16 项）；
  此前两次直连曾 SSL 重置/超时。每次先试直连，失败再用 WebFetch 抓 `https://github.com/trending?since=daily`
  拿官方榜单（约 16 条），用 prompt 提取 repo / 语言 / 总星数 / forks / stars today / 简介。
- 用户禁止走 GitHub Search API（撞 IP 限额 403）。
- 抓取数字是抓取时刻快照，多次抓取会有个位到十位浮动，采用首次抓取值即可。

## 执行流程（已验证）
1. `python fetch_trending.py`（urllib + 正则 article.Box-row）→ 落盘 `trending_data.json`；失败则 WebFetch 兜底。
2. 把当日数据同步进 `build_report.py` 的 `REPOS`（repo/语言/today/total/中文简介）；
   `DATE` / `WEEKDAY` / `SNAPSHOT` / `FETCH_METHOD` 也要按实际改写。
3. `python build_report.py` 生成日报：`build_signals()` 会自动在工作区找日期早于今天的最近一份日报，
   逐项解析 `<td class="num today">` 并生成三张信号卡；找不到基准则输出「无对比基准」。
   商机方案按 `sort_key`（最早回本天数）自动排序并标记最先试手的两个。
4. 校验（脚本见临时目录 validate_report.py 思路）：DOCTYPE/闭合、16 链接、10 条降序条形图、
   冠军红色、3 信号卡、6 方案各 5 字段、抓取方式与快照时间、无外链资源。
5. `present_files` 打开预览 → `send_automation_result` 汇报 → 回写本 memory。

## 历史
- 2026-11-28：首次执行成功。榜单 16 项，今日新增 star 合计 +8,316，冠军 elementalsouls/Claude-BugHunter（+1,608）。
  产出 `GitHub热门项目商机日报-2026-11-28.html`，已 present_files 预览。
- 2026-11-30（首次）：urllib 直连失败（SSL 连接重置），网页抓取兜底拿到 16 项，合计 +8,114，冠军 Claude-BugHunter（+1,221）。
  产出 `GitHub热门项目商机日报-2026-11-30.html`，已预览。
- 2026-11-30 12:43（重跑）：urllib 直连成功，16 项数据不变，快照 12:43 GMT+8。重写 `build_report.py`：
  补齐此前缺失的「③ 重要信号标记」自动对比（基准自动选 11-28）、商机方案改按回本速度排序 + 最先试手提示、
  头部写明真实抓取方式与快照时间。信号结论：逆势上涨仅 2 项（app-store-compliance +35%）、整体 -17%、
  冠军 -24%、跌幅最大 minimind -47%。14 项校验全过，已 present_files 预览并回报。
