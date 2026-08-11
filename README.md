# MCP-GUI-Manager

Windows 本地 MCP 可视化管理器（**`0.1.4` 已收敛**）。

默认管理 Cursor `mcp.json`；可通过「切换」探测并选用本机 **TRAE / Claude Desktop** 等配置路径（需人工确认，非自动多端管理）。

## 红线

1. **全程纯本地** — 无网络、无账号、无云端上传  
2. **不改** `msgto` 等外部项目  
3. **不强制覆盖** 原始 `mcp.json`（写前备份；坏 JSON 拒写）  
4. **不引入** 云端 / 账号 / 遥测  

## 快速上手

```bat
cd /d D:\github\mcp-gui-manager
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

或运行打包产物：`dist\MCP-GUI-Manager.exe`（含本批主题改动需重新执行下方打包脚本）。

| 操作 | 说明 |
|------|------|
| 快捷键 | `Ctrl+S` 保存 · `Ctrl+N` 新建 · `Ctrl+F` 搜索 · `Ctrl+Z` 回滚 · `Esc` 关弹窗 |
| 护眼 | 顶栏开关，对比度降一档（夜间更舒服） |
| 主题 | 跟随系统 / Linear / Raycast / Supabase / Cursor / Vercel / Claude |

## 打包

```bat
pip install -r requirements.txt
pip install pyinstaller==6.14.1
scripts\build_release.bat
```

| 脚本 | 用途 |
|------|------|
| `scripts\build_release.bat` | 正式版：`--onefile --windowed` |
| `scripts\build_debug.bat` | 调试版：带控制台 |

产物：`dist\`。主题 JSON 已内嵌。系统：**Windows 10/11 64-bit**。

### 便携模式

exe 同级放空文件 `portable.flag` → 偏好 / 备份 / 日志写入同级 `portable\`。

## 故障排查

| 现象 | 处理 |
|------|------|
| 测试 Timeout | 命令不是 MCP（如裸 `python`）属正常；补全脚本/参数 |
| 命令不存在 | 装运行时或填绝对路径；失焦会浅红提示 |
| 客户端占用 | 是=立即写；否=等该客户端退出再写 |
| JSON 损坏 | 「修复 JSON」或「回滚」 |
| 只读无法保存 | 取消 mcp.json 只读 |
| 看日志 | 「打开日志」或 `%LOCALAPPDATA%\MCP-GUI-Manager\logs\` |

## 路径

- Cursor 配置：`%APPDATA%\Cursor\User\globalStorage\cursor.mcp\mcp.json`  
- 应用数据：`%LOCALAPPDATA%\MCP-GUI-Manager\`（或便携 `portable\`）

## 文档

- [handto.md](./handto.md) — 交接与当前状态  
- [CHANGELOG.md](./CHANGELOG.md) — 版本记录  
- [DESIGN.md](./DESIGN.md) — Linear 设计权威（主题色参考）  
