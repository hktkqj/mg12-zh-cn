# GitHub Release 发布流程

[工作流](../.github/workflows/release.yml)只在 GitHub 执行不依赖游戏的测试和成品检查。完整构建及安装验收在持有游戏原件的 Windows 电脑上完成。无需向 GitHub 提供游戏资源、Steam 账户或个人令牌。

| 触发方式 | 结果 |
|---|---|
| 拉取请求或推送到 `main` | 在 Ubuntu 和 Python 3.14 下执行单元测试 |
| 推送匹配 `src/package.py` 中 `VERSION` 的版本标签 | 测试通过后，使用 [发布说明](release-notes.md) 创建 Release 草稿 |
| 在 Actions 中选择同一标签并输入本地 ZIP 摘要 | 核验草稿和附件，成功后发布。形如 `v0.1.0-rc.2` 的标签标为预发布，形如 `v0.1.0` 的标签标为正式版 |

## 一、准备源码和成品

1. 首次公开前核对[分发权利](../NOTICE.md)、仓库可见性及提交身份。仅将独立源码仓库接入 GitHub。请勿上传完整 RAW、游戏备份、英日文本导出、截图、存档或安装测试目录。
2. 更新 [VERSION](../src/package.py)、[变更记录](../CHANGELOG.md)、[发行说明](release-notes.md)、[首页](../README.md)和[安装说明](../installer/README.md)。发布新译文时复核成品摘要及游戏内显示。
3. 按[构建指南](build.md)在本机运行单元测试、构建及 `tests/smoke.py` 安装恢复测试。使用本次提交对应的 ZIP 和同名 `.sha256`，不要混用旧版附件。保留本地 SHA-256 供最后确认。

```powershell
$tag = 'v0.1.0-rc.2'
$zip = ".\dist\MG12-ZH-CN-$tag-steam20367927.zip"
python -B -X utf8 .\src\package.py --verify $zip
Get-FileHash -Algorithm SHA256 -LiteralPath $zip
git status --short
git remote -v
```

## 二、创建草稿

确认目标仓库已配置为 `origin`，源码变更已提交且工作区干净。先推送默认分支，让 GitHub 注册手动工作流。确认仓库允许 Actions 创建 Release。发布任务使用内置 `GITHUB_TOKEN` 的 `contents: write` 权限，测试任务只读。建议仅允许发布维护者创建和修改 `v*` 标签。

```powershell
git push -u origin main
git tag -a $tag -m "MG12 ZH $tag"
git push origin "refs/tags/$tag"
```

查看 **Actions → Test and release**。标签必须与打包版本完全相符。任务成功后，在 **Releases** 中编辑对应草稿，只上传 ZIP 和同名的 `.sha256` 两个附件，保存为草稿。

## 三、校验并发布

打开 **Actions → Test and release → Run workflow**。在分支或标签选择器中选择本次发布的标签，输入本地验收过的 ZIP 的 64 位 SHA-256，执行工作流。此操作会在校验成功后对仓库读者发布补丁。

工作流核对草稿标签、附件数量和文件名、手动输入的摘要、校验文件、压缩包内 10 个文件、安装脚本及许可与标签源码的一致性、原件摘要和差分摘要。发布前再次检查附件 ID。任何检查失败都会停止发布。修正草稿附件后可以重新执行手动步骤。已发布版本请使用新标签更新。

云端无法用游戏原件验证差分重建和实机显示，仍需保留本机验收结果。GitHub 自动生成的源码归档与玩家 ZIP 用途不同。
