# mcp-gui-manager — Agent 入口

<!-- dev-standard:begin -->
# dev-standard 接入（由 adopt_project.py 管理；请保留 begin/end 标记）

standard_version: 0.1.20
standard_path: D:\github\dev-standard
profile: none
adopted_at: 2026-12-30

本项目（mcp-gui-manager）已接入用户个人开发标准 `dev-standard`。完整规则以 `D:\github\dev-standard\AGENTS.md` 与 `CONSTITUTION.md` 为准；本项目既有文档与产品红线优先。

## 自动生效（用户无需提醒）

- 用户只需正常描述需求，**不需要**说“按标准/集合讨论/写 SPEC/做调研”。
- 新功能/中改：按 L2 走 `spec-change`，先按 `templates/audit/FUNCTIONAL-CHECKLIST.md` P 节做集合讨论 + GitHub 开源/抖音等其他平台同类项目调研 + 功能性与操作体验建议，写 SPEC 并等用户确认后再改代码；只说“增加新功能”未说具体内容时先问清目标。
- 小修/单点 bug：按 L1 最小改动 + 针对性验证；bug 修复优先补回归测试，按 `D:\github\dev-standard\skills\test-standard\SKILL.md` 记录测试证据。
- 检查/走查：按 `walkthrough-audit` 与 `FUNCTIONAL-CHECKLIST.md` / `UI-QUALITY-CHECKLIST.md` / `PERFORMANCE-STABILITY-CHECKLIST.md` 核对并标注证据级别；测试计划/用例/覆盖率按 `D:\github\dev-standard\skills\test-standard\SKILL.md` 与 `templates\audit\TEST-PLAN.md`。
- 发版/打包：读 `release-audit` 并运行 `artifact_audit.py`；发布前执行 `verify.py --project . --gate release`（未执行写未执行）；仍需用户明确发版指令。
- 首次接入/升级改造：读 `D:\github\dev-standard\skills\adopt-project\SKILL.md`；任何升级改造改动前先备份（`python D:\github\dev-standard\scripts\backup_project.py --project <项目目录>`）。
- 会话未加载本文件时，兜底口令“按标准做”。

## 常用命令

```powershell
python D:\github\dev-standard\scripts\verify.py --project . --run --gate change
python D:\github\dev-standard\scripts\verify.py --project . --run --gate release
python D:\github\dev-standard\scripts\doc_check.py --project .
python D:\github\dev-standard\scripts\backup_project.py --project .
```
<!-- dev-standard:end -->
