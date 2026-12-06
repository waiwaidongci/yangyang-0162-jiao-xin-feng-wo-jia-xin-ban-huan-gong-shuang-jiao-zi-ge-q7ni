# 胶芯 · 蜂窝夹芯板换供双胶资格

缙石夹芯板作坊由两名工艺员和一名班长管理热压线。上胶、下胶换供时，纸本小试数据、供应商批次权限和工单面积分散，易出现上下料相反、窗口越期和超额领料。胶芯将这些记录串成随工单可追查的资格窗口。

## 工作流程

1. 比对 GLUE-RIV 的上面资格与 GLUE-BLD 的下面资格。
2. 检查 21 张纸芯基材双面剥离试片。
3. 对 BOND-23 做非负拟合，检查双面剥离裕量。
4. 试填对调上下胶或超过 4 月 30 日的窗口并看到拒绝。
5. 发出 180 m² 四月换供窗口，第一单先占 150 m²。
6. 实耗结算为 118 m² 后释放余量，允许下一单申请 50 m²。

## 启动

```sh
cp .env.example .env
docker compose config --quiet
docker compose up -d --build --wait
docker compose exec -T backend python -m scripts.seed_demo
```

网关从 `127.0.0.1:18561` 提供 API 和 [OpenAPI](http://localhost:18561/docs)。FastAPI 直连端口 19561，PostgreSQL 外部端口 18061。向 `/api/auth/login` 提交演示账号，后续使用 `Authorization: Bearer <token>`。用 `docker compose down` 停止并保留数据。

| 角色 | 演示账号 | 操作 |
|---|---|---|
| operator | operator@demo.local | 录入胶批、试片、组合，提出压机工单 |
| reviewer | reviewer@demo.local | 维护面别许可，签发换供窗口及实耗确认 |
| viewer | viewer@demo.local | 读取窗口及面积余额 |

三组演示密码均为 `Demo-Repair-2026`。

| 模块 | 接口 |
|---|---|
| 批次和面别许可 | operator 建 /api/adhesives，reviewer 建 /faces |
| 双面试片 | operator/reviewer /api/trials |
| 配方窗口 | reviewer POST /api/bonding-recipes/{code}/windows |
| 压机工单 | operator POST /issues，reviewer POST /consume |

## 计算口径

以常数项、上面胶 g/m² 和下面胶 g/m² 为输入，使用 SciPy NNLS 分别拟合上下面剥离力。每四条取一条测留出 MAE，限定投胶量在训练观测范围，允许模型申请后每面以预测减去 MAE 作为小试裕量。

## 开发和配置

`backend/domain` 包含领域模块，`backend/migrations` 定义持久索引和约束，`backend/foundation` 管理 JWT、事务和工作进程队列。采用 Python 3.11、FastAPI、Pydantic、NumPy、SciPy 和 scikit-learn，PostgreSQL 16 持久化业务记录，Redis 7 提供登录限流和就绪探针，Nginx 提供纯 API 网关，独立 worker 执行模型。

独立开发在 backend 目录安装 `requirements.txt`，设置 `DATABASE_URL`、`REDIS_URL` 和 `JWT_SECRET`，运行 `uvicorn app:app` 及 `python -m worker`。worker 需要 `/var/lib/workbench` 写权限。Compose 的端口、项目名、密码、JWT 密钥及数据种子由 .env 的 `GATEWAY_PORT`、`BACKEND_PORT`、`DB_PORT`、`COMPOSE_PROJECT_NAME`、`DB_PASSWORD`、`JWT_SECRET`、`SEED_DEMO` 控制。共享环境需换密钥并禁用 demo seed。

角色定义位于 `foundation/auth.py` 与 `000_foundation.sql`。面别和基材定义在 adhesive_lots.py、100_glue_authorizations.sql、110_peel_trials.sql 和 130_recipe_windows.sql。压机工单用 closed_at 表示是否完成。

剥离力和资格日期为合成样例，配方窗口用于演示面积核算，不驱动物料设备。 许可证见 [LICENSE](LICENSE)。
