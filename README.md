# TomatoTrace 棚知｜BIO3514 数据库课程项目

版本 `v1.2.0-bio3514` · 2026-12-21 · 鲁茸农布。前端 React/Vite，后端 Flask-RESTful，存储 PostgreSQL 18。首次运行请解压提交包中的 `tomato-trace-source.zip`，从含 `frontend`、`backend` 和 `scripts` 的**源码根目录**打开 PowerShell 7。提交包根目录的 `RELEASE.json` 和 `SHA256SUMS.csv` 分别标记源码提交与附件摘要。

## Windows 本机部署（首选）

需要 Python 3.13、Node.js 22、PostgreSQL 18 客户端及服务器、Nginx。将各程序加入 PATH。先安装依赖；建议解压到无空格的英文路径，首次下载需联网。建议目录 `C:\TomatoTrace`。数据库基础演示不要求下载模型。

```powershell
python -m pip install -r backend/requirements.txt
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
```

在同一窗口设置仅供本机使用的口令。首次启动会新建专用集群，后续请使用**相同数据库口令**。本命令只需输入数据库口令，不是网页登录密码。不要将口令存入仓库。

```powershell
$env:PGPASSWORD = Read-Host '课程专用本地数据库口令' -MaskInput
$env:JWT_SECRET = [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
& ./scripts/postgres_dev.ps1 -Action Start
$env:API_BASE_URL = 'http://127.0.0.1:8000/api/v1'
python scripts/init_db.py
python scripts/verify_snapshot.py
python -m waitress --listen=127.0.0.1:8000 --threads=8 backend.wsgi:app
```

`verify_snapshot.py` 对比未操作的初始数据，仅首次验收运行；已有写入时会出现预期差异，切勿清空原库。集群目录 `%LOCALAPPDATA%\TomatoTrace-BIO3514-v120\postgres`，仅监听 `127.0.0.1:55437`。脚本设置本窗口的 DATABASE_URL 与 TEST_DATABASE_URL。非默认安装位置可传 `-PgBin`。数据库口令与本地 JWT 签名值均不写入源码。演示角色为模拟用户，禁止直接对公网开放。

第二个窗口也在源码根目录运行：

```powershell
& ./scripts/start_nginx.ps1 -Action Test
& ./scripts/start_nginx.ps1 -Action Start
Invoke-RestMethod http://127.0.0.1:8080/api/v1/health
```

浏览器打开 `http://127.0.0.1:8080`，管理员 `admin / admin123`，观测员 `observer / observer123`。浏览器 → Nginx（保留 `/api/v1/` 路径）→ Waitress → Flask → PostgreSQL。Nginx 转发 API，其他页面支持单页应用深链刷新。`NginxExe` 参数可指定程序路径。Vite 开发入口 `npm.cmd --prefix frontend run dev` 的 5173 端口不同于答辩部署。

停止时，第二窗口运行 `& ./scripts/start_nginx.ps1 -Action Stop`，第一窗口按 Ctrl+C 停止 Waitress，再执行 `& ./scripts/postgres_dev.ps1 -Action Stop`。Nginx 日志在 `logs/`，数据库日志在专用集群上级目录 `postgres.log`，Waitress 日志见第一窗口。端口占用请先核对进程归属，不要强停其他服务。服务重启后如旧登录失效，退出并重新登录。启动时短暂 502 请先确认后端健康检查已就绪。

## 两分钟现场演示

1. 总览选东棚北区；传感器页核对 10 月 31 日至 11 月 1 日湿度，576 条有效记录，均值 73.232%。切换分区后页头和指标同步更新。
2. 图像库筛选公共来源和 `yellow`，打开一张图的许可、哈希和来源。40 张图是公共测试图像，不是温室实拍。
3. 管理员在「证据与处理」新建测试申请；退出后以观测员尝试批准，应看到拒绝。换管理员批准、模拟执行，刷新查看状态。无真实设备动作。
4. 在「棚知 AI」选择不附图，输入「记录一下昨天浇水。」再修正为「不是浇水，是喷了叶面肥。」查看 v1 与 v2。无模型时用规则模式演示数据库工具。历史版本不删除。
5. 展示 `docs/eval/recovery.md`、`verified-snapshot.json` 及回滚测试。演示时请用专用演示库，不要操作真实数据。

## 测试、备份及独立恢复

测试需要独立的空测试库，库名以 `_test` 结尾；不要指向业务或演示库。测试使用全新空库，重复运行请另建空测试库并重新设置 TEST_DATABASE_URL（此前库中的数据会保留）。首次运行上面的数据库脚本后，在已设置环境变量的窗口运行以下命令。live E2E 会在当前运行的**演示服务**写入测试会话和农事记录，请只对隔离演示实例启用。

```powershell
python -m pytest -q tests
npm.cmd --prefix frontend test -- --run
# 仅当已启动隔离服务并准备好写入测试数据：
$env:RUN_LIVE_E2E='1'
$env:LIVE_API_URL='http://127.0.0.1:8080/api/v1'
python -m pytest -q tests/test_end_to_end.py
```

在本机集群运行时，`& ./scripts/backup.ps1` 默认生成不重名的本机备份。下面的恢复命令**仅针对新建空库**。将 `-DumpPath` 指向提交包的数据库文件。示例假设外层提交包解压后 `database` 目录与解压的源码文件夹并列。

```powershell
createdb -h 127.0.0.1 -p 55437 -U tomato_dev tomato_check_restore
$target = 'postgresql://tomato_dev@127.0.0.1:55437/tomato_check_restore'
& ./scripts/restore.ps1 -DumpPath '../database/tomato_trace.dump' -TargetDatabaseUrl $target
$previous = $env:DATABASE_URL
try { $env:DATABASE_URL=$target; python scripts/verify_snapshot.py } finally { $env:DATABASE_URL=$previous }
```

## 备选部署及可选模型

Docker Compose 仅完成配置解析。需要可用的 Docker 引擎和镜像下载条件。使用新的项目名、单独的数据卷和不含连接串保留字符的随机口令，不要与历史卷混用：

```powershell
$env:POSTGRES_PASSWORD=[guid]::NewGuid().ToString('N')  # 同一卷后续启动须沿用该值
$env:JWT_SECRET=[guid]::NewGuid().ToString('N')+[guid]::NewGuid().ToString('N')
docker compose -p tomato_bio3514_v120 -f deployment/docker-compose.yml config --quiet
docker compose -p tomato_bio3514_v120 -f deployment/docker-compose.yml up --build
# 另一个已设置相同环境变量的终端：
docker compose -p tomato_bio3514_v120 -f deployment/docker-compose.yml logs --tail 60
docker compose -p tomato_bio3514_v120 -f deployment/docker-compose.yml down
```

PostgreSQL 18 卷挂载在 `/var/lib/postgresql`。容器内后端用 Gunicorn。需要模型时另装 Ollama，准备 `qwen3:4b` 和 `qwen2.5vl:3b`；权重不在源码中，模型离线时不声称完成真实推理。

## 源码索引

`db/migrations/` 是八个迁移；`db/queries/` 是 Q1–Q10；`data/mock/shared_v1/` 保存模拟数据与文件摘要，`data/raw/plantdoc/manifest.csv` 保存公共图像来源；`docs/diagrams/`、`docs/data-dictionary.csv`、`docs/api/openapi.yaml` 分别是模型图、字段字典和接口规范。`tests/` 提供约束、权限、事务及联调验证。`scripts/package_releases.ps1` 用于将已备齐材料的目录封装成新 ZIP，不修改已有发布包。

