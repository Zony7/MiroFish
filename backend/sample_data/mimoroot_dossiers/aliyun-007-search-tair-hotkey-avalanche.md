# 阿里云搜索链路故障：Tair 热点 Key 失效引发缓存雪崩

## 事件摘要
- 2026-03-20 晚间，搜索结果接口出现明显抖动，部分请求延迟超过 4 秒。
- 事故窗口内，`search-service` 对 `tair-search-cache` 的命中率从 97% 跌到 41%，数据库读压力急剧上升。
- 当天 18:00 平台团队统一调整了一批热门 Key 的 TTL 策略。

## 影响范围
- 首页搜索、类目筛选和推荐接口延迟明显，部分用户看到空结果或加载超时。
- 下游 `rds-search-readonly` 压力快速上升，但写链路暂未受明显影响。
- 当前属于 P2，若数据库继续升压，30 分钟内可能升级为 P1。

## 时间线
- 18:00 缓存策略任务调整热点 Key TTL。
- 18:07 第一批热点 Key 集中过期。
- 18:10 `search-service` RT 从 140ms 升到 920ms。
- 18:12 CloudMonitor 告警：`rds-search-readonly cpu > 85%`。
- 18:16 SLS 日志出现大量 `cache miss fallback to db`。
- 18:23 紧急预热部分热词缓存后，延迟有所回落。

## 观测信号
- CloudMonitor: `tair-search-cache` 命中率断崖式下降。
- CloudMonitor: `rds-search-readonly` CPU 与活跃连接数同步抬升。
- SLS: 搜索服务日志中高频出现 `fallback to db due to key expired`。
- ARMS: 主要耗时集中在数据库查询与结果拼装，应用节点 CPU 次级升高。

## 近期变更
- 热门搜索词 TTL 由“随机抖动过期”改成固定整点过期。
- 推荐服务同时将预热批次从按关键词分散改成单批执行。
- 未发现搜索服务版本变更。

## 系统拓扑
- Client -> `api-gateway` -> `search-service`
- `search-service` -> `tair-search-cache`
- `search-service` -> `rds-search-readonly`
- `search-service` -> `recommend-service`

## 初步判断
- 高概率是热点 Key 同时失效触发缓存雪崩，随后把读压力打到数据库。
- 如果不尽快恢复缓存命中率，数据库会成为新的瓶颈点。
- 次要风险是推荐服务预热节奏不合理，未能及时填补热点空洞。

## 已执行动作
- 紧急恢复随机过期策略。
- 手动预热前 5000 个热门搜索词。
- 对搜索接口开启分级降级，限制非核心筛选项。
