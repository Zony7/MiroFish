# MimoRoot 样例数据说明

更新时间：2026-03-23

## 两类本地样例

当前仓库已准备两类样例：

1. 结构化事件样例包
- `aliyun_incident_001`

路径：

- `/Users/zonyyueli/MiroFish/backend/sample_data/mimoroot/aliyun_incident_001`

2. Incident dossier 文本样例
- `/Users/zonyyueli/MiroFish/backend/sample_data/mimoroot_dossiers`
- 当前共 9 份，覆盖 Redis 配置回归、RDS 连接耗尽、CoreDNS 解析故障、SLB 健康检查抖动、RocketMQ 积压、OSS/STS 权限回归、Tair 缓存雪崩、ALB Ingress 路由回归、RDS 只读复制延迟

## 结构化样例包内容

- `incident_context.json`
- `cloudmonitor.json`
- `arms_traces.json`
- `sls_logs.json`
- `actiontrail.json`
- `topology.json`

## 用法

### 方式 1：用结构化样例包

请求示例：

```json
{
  "project_id": "proj_xxx",
  "sample_bundle": "aliyun_incident_001"
}
```

### 方式 2：用 Incident Dossier 样例

请求示例：

```json
{
  "project_id": "proj_xxx",
  "sample_dossier": "aliyun-001-order-redis-timeout-regression"
}
```

### 方式 3：直接粘贴 Markdown Dossier

先解析预览：

```json
{
  "dossier_name": "inline_dossier",
  "dossier_markdown": "# 故障标题\n\n## 事件摘要\n- ..."
}
```

创建 diagnosis：

```json
{
  "project_name": "MimoRoot Diagnosis Sandbox",
  "dossier_markdown": "# 故障标题\n\n## 事件摘要\n- ..."
}
```

### 方式 4：上传 dossier 文件

使用 `multipart/form-data` 调用：

- 字段名：`file`
- 支持格式：`.md` `.markdown` `.txt` `.pdf`

后端会先抽取文本，再按 dossier 结构解析。

### 统一诊断流程

1. 先创建 `project`
2. 创建 diagnosis
3. 启动 diagnosis
4. 读取 artifacts：

- `raw_bundle.json`
- `normalized_bundle.json`
- `incident_dossier.json`
- `evidence.json`
- `hypotheses.json`
- `severity.json`
- `report.md`

## 接口

- `GET /api/diagnosis/sample-bundles`
- `GET /api/diagnosis/dossier-samples`
- `POST /api/diagnosis/dossier/parse`
- `POST /api/diagnosis/dossier/parse-file`
- `POST /api/diagnosis/create`
- `POST /api/diagnosis/start`
- `POST /api/diagnosis/report`
