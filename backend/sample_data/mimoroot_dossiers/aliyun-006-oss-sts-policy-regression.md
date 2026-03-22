# 阿里云对象存储故障：STS 策略回归导致上传链路 AccessDenied

## 事件摘要
- 2026-03-07 上午，商家后台上传商品图片大量失败，前端直接提示“上传失败，请稍后再试”。
- 失败请求集中报 `AccessDenied`，并且仅影响通过临时凭证上传 OSS 的新版本前端。
- 事故前 20 分钟，安全团队更新了 OSS 上传角色的 RAM policy。

## 影响范围
- 影响商家商品图片上传、营销海报生成和部分用户头像更新。
- 读链路不受影响，已有资源访问正常。
- 故障偏向局部业务，但涉及核心运营后台，严重度为 P2。

## 时间线
- 09:10 安全团队更新 `role-oss-upload` 的 RAM policy。
- 09:18 第一批上传失败告警出现。
- 09:21 SLS 日志中开始集中出现 `AccessDenied: Anonymous access is forbidden for this operation`。
- 09:24 前端网关监控显示上传失败率超过 30%。
- 09:31 回滚 RAM policy 后，失败率快速回落。

## 观测信号
- SLS: 上传回调接口日志出现 `AccessDenied`、`SignatureDoesNotMatch`。
- CloudMonitor: OSS bucket 请求量平稳，无明显容量或网络问题。
- 仅使用 STS 临时凭证的新前端版本受影响，老版本服务端代传链路正常。
- Trace 显示错误集中在凭证换取后首次 PutObject。

## 近期变更
- RAM policy 新增了对对象前缀的限制，并删除了历史兼容通配。
- 前端同日上线了新的分目录命名规则。
- 未发现 OSS bucket 策略和跨域规则调整。

## 系统拓扑
- Browser -> `upload-gateway`
- `upload-gateway` -> STS AssumeRole
- Browser 使用临时凭证 -> `oss-product-assets`
- 运营后台与头像上传共用 `role-oss-upload`

## 初步判断
- 最可能原因是 RAM policy 与新目录命名规则不兼容，导致临时凭证权限不足。
- 问题更像权限/策略回归，不像 OSS 服务本身异常。
- 若不及时回滚，运营与用户内容生产链路都会持续受损。

## 已执行动作
- 已回滚 `role-oss-upload` 的 RAM policy。
- 对上传失败请求做重试补偿。
- 正在梳理对象前缀约束与前端目录命名策略。
