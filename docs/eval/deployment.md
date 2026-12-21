# 原生部署实测记录

2026-12-21，Windows 本机隔离环境。Python 3.13.7、Node.js 22.23.2、Vite 5.4.11、Flask 3.1.2、Waitress 3.0.2、Nginx 1.31.8、PostgreSQL 18.6。依赖版本见 backend/requirements.txt 与 frontend/package-lock.json。

| 项目 | 实测结果 |
|---|---|
| PostgreSQL | 仅回环地址，隔离端口 56841；便携启动脚本另测 56843。README 默认 55437 |
| 前端 | npm ci 后完成生产构建，静态资源由 Nginx 提供 |
| 代理 | 以 18632 → 18631 代替 8080 → 8000，除端口外使用随包的原生配置，Nginx 配置检查通过，保留 /api/v1/ 前缀 |
| 健康检查 | Waitress 就绪后 GET /api/v1/health 返回 200，status 与 database 均为 ok |
| 深链 | 刷新 /admin/sensors 返回 200 并重新渲染 576 条采样统计 |
| 错误传播 | 缺失图像返回 404 JSON 而非 React 页面；未定义 API 返回后端 404，不落入前端首页 |
| 浏览器 | Chrome 实测登录、切换分区、查询、筛选、详情、审批、403、模拟与纠错，见 browser-trace.json |
| 备用容器 | docker compose config --quiet 成功；容器引擎未运行，本次未验证 Docker 启动 |

原生演示不使用真实设备；运行时未加载模型，网页纠错与联调采用规则模式。视频由隔离服务的网页实测截图与结果页组成，并非连续录屏。首次访问前等待后端就绪。详细复现步骤见项目根目录 README。
