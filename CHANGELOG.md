# Changelog

版本约定：`0.1.x` 仅稳定性 / 体验 / 打包；`0.2.0` 起才开放需求扩充。

## 0.1.4 — 2026-08-11

体验小补 + 正式打包收敛。

- 进入应用主窗口默认最大化（还原后仍用偏好尺寸）
- 明确取消「项目台账」等旁路方向；0.2 仍冻结
- 虚拟冒烟通过后打 `v0.1.4` 回退点并重打 release exe

## 0.1.3 — 2026-08-10

本机客户端**探测层**（非多客户端管理 UI）。**已收敛。**

- 目录：`utils/client_catalog.py` + `utils/client_detect.py`
- 支持探测：Cursor、Trae CN、TRAE SOLO CN、Trae 国际版、Claude Desktop
- 「切换」弹窗：高/中/低可信、选用 / 新建空白配置 / 忽略；顶栏显示当前客户端
- 重启/保存/导入/回滚等提示跟当前客户端动态文案，不再写死「Cursor」
- 原则：只推荐、用户确权才切换；prefs `detect_blacklist`；零网络
- 虚拟冒烟：`scripts/smoke_0_1_3.py`；0.2 多端管理仍冻结

## 0.1.2 — 2026-08-10

体验与主题收敛版（功能面冻结）。

### 功能
- 快捷键：Ctrl+S / N / F / Z、Esc、Delete
- 备份备注、筛选、可自定义天数清理
- 禁用淡化；全部启用/禁用；导出仅启用或全部
- 标题 `[*]`；关闭三选（保存 / 放弃 / 取消）
- command 失焦预检；失效路径清理；写入二次校验；只读拦截
- 批量测试；打开日志目录；批量删除二次确认
- `utils/constants.py`；日志轮转 5MB

### 主题 / UI
- 顶栏「护眼」：`prefs.comfort_mode`，对比度降一档
- Cursor / Linear 色值靠拢 awesome-design-md；输入框 `FIELD_BG` + 常驻边框
- 修 ScrollableFrame 黑底、Label 贴片；热重载同步 CTk ThemeManager
- 空状态 / 编辑提示 / 首次向导文案打磨

### 保持
- 便携 `portable.flag`、双打包脚本、模板预览、进程锁、三级备份与回滚

### 冻结
- 多客户端 / 联网市场 / 第三方插件

## 0.1.1 — 2026-08-10

### 稳定性
- 三级备份：`%LOCALAPPDATA%\MCP-GUI-Manager\backup`；滚动 30 份 / 按天清理；旁路 `.bak_`
- 应急回滚面板；写入前 JSON 强校验；「修复畸形 JSON」
- Cursor 进程占用：立即写入 / 延迟写入 / 取消

### 适配与体验
- 多路径扫描与切换；主题热重载；窗口尺寸记忆
- 连通性分步诊断；列表搜索与批量启停；模板预览与个人模板
- 首次启动向导；可选便携模式

### 工程
- 统一数据目录：prefs / backup / templates / logs / cache
- 本地分级日志；README 固化打包脚本；requirements 锁版本

## 0.1.0 — 初版

列表 / 表单 / 保存备份 / 测试 / 导入导出 / 模板 / 中英 / 多主题。
