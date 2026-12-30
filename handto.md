# MCP-GUI-Manager — 交接备忘

> 最后更新：2026-12-30  
> **版本：`0.1.6`** · 状态：**已收敛（界面/体验走查修补完成并本地打包）**  
> 权威：本文档 · 代码根：`D:\github\mcp-gui-manager` · 已接入 dev-standard 0.1.20

## 1. 目标

纯本地 Windows 客户端，可视化管理 MCP 配置（默认 Cursor；「切换」可探测本机 TRAE / Claude 等路径，用户确权后才换）。

## 2. 阶段

| 阶段 | 状态 |
|------|------|
| 0.1.1～0.1.2 体验 / 主题 | **完成并收敛** |
| 0.1.3 本机探测 + 动态客户端文案 | **完成并收敛** |
| 0.1.4 启动最大化 + 正式打包 | **完成并收敛** |
| 0.1.5 稳定性/数据安全修补（dev-standard 接入） | **完成并收敛** |
| 0.1.6 界面/体验走查修补（W-001～W-011） | **完成并收敛** |
| 0.2.0 多客户端并列 / 市场 / 插件 | **冻结** |
| 项目台账等旁路新工具 | **已取消，不做** |

## 3. 收敛结论

| 项 | 说明 |
|----|------|
| **做什么** | 单路径管理 + 探测切换；顶栏身份；动态客户端文案；启动最大化；保存不丢未知字段/顶层键/远程 `url/headers/cwd/transport`；握手支持延迟响应；原子写+校验失败回滚；界面布局/表单/日志/主题/弹窗/模板/测试 busy 体验修补 |
| **不做什么** | 多客户端并列 UI；自动切换；联网市场；改 msgto；项目台账/扫盘聚合；远程 SSE/HTTP 连通性测试（0.2.0 冻结） |
| **测试** | `tests/`（38 项 unittest，含 `test_theme_contrast.py` / `test_ui_walkthrough_fixes.py`）· `smoke_0_1_2.py` · `smoke_0_1_3.py`；`verify --gate change` 通过（3/3） |
| **产物** | `dist\MCP-GUI-Manager.exe`（0.1.6，约 12.07 MB；artifact_audit PASS） |
| **回退点** | 上轮 0.1.5 快照；本轮改前备份 `backup/pre-standard-20261230-124425`（`D:\Backups\dev-standard\mcp-gui-manager\20261230-124425`）；`v0.1.4` → `255074f`；接入前备份 `backup/pre-standard-20261230-122134` |
| **红线** | 零网络；写前备份；坏 JSON 拒覆盖 |
| **按需** | 远程：https://github.com/yezhihua419-beep/mcp-gui-manager |
| **SPEC / 审计** | `specs/20261230-ui-0.1.6/SPEC.md` · `specs/20261230-ui-0.1.6/TEST-PLAN.md` · `audits/2026-12-30-ui-walkthrough.md`（含修复复核） |

## 4. 续跑

```bat
cd /d D:\github\mcp-gui-manager
.\.venv\Scripts\activate
python main.py
```

或双击：`dist\MCP-GUI-Manager.exe`

门禁：`python D:\github\dev-standard\scripts\verify.py --project D:\github\mcp-gui-manager --run --gate change`