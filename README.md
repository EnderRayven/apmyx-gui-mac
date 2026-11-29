# apmyx for macOS · Apple Silicon

**Unofficial macOS adaptation of [rwnk-12/apmyx-gui](https://github.com/rwnk-12/apmyx-gui).**

本 fork 为原版 apmyx 提供 Apple Silicon Mac App 构建与本地 Wrapper 集成。
保留原项目的 GUI 和下载后端，新增独立运行环境、App 内登录和 macOS 打包流程。
原作者与上游贡献者的版权、署名及 GPL-3.0 许可证保持不变。

> **当前版本：macOS Beta。** 提供源码、构建脚本和预编译 DMG。
> Beta 使用临时签名，尚未完成 Developer ID 签名和 Apple 公证；仅面向 Apple Silicon、macOS 27+。
> 本 fork 是非官方 Mac 适配版，完整功能矩阵和干净机器验收仍在进行。

**[下载 Beta DMG](https://github.com/EnderRayven/apmyx-gui-mac/releases/tag/v1.1.1-macos.3)** ·
[SHA-256 与版本说明](https://github.com/EnderRayven/apmyx-gui-mac/releases/tag/v1.1.1-macos.3)

下载后将 `apmyx.app` 拖入 Applications。若 macOS 因未公证阻止启动，可在确认来源后按系统的
“隐私与安全性”提示允许本次打开；无需关闭系统安全检查。

## 支持范围

| 项目 | 当前范围 |
| --- | --- |
| 架构 | Apple Silicon / arm64；不提供 Intel 或 Universal 2 构建 |
| 系统 | 当前本机构建验证于 macOS 27.0.1，App 最低版本设为 macOS 27；更早版本未验收 |
| 默认引擎 | Wrapper Lite；本地或自行配置的远程服务 |
| 运行环境 | 构建后随 App 包含 Python/Qt、bridge、FFmpeg/FFprobe、QEMU 和固定版本客体资源 |
| 其他引擎 | 保留 Wrapper v2 / Legacy 接口；服务需自行配置，Legacy 部分功能需要 MP4Box / mp4decrypt |
| 账号 | 使用者自行准备有效的 Apple Music 订阅并在本机登录 |

## 相对上游的主要改动

- 增加 arm64 `.app`、DMG、ZIP 构建脚本，以及嵌套组件签名和可选公证流程。
- 将配置、日志和 Wrapper 会话移至用户目录，更新 App 时保留会话。
- 打包独立 Wrapper helper，提供 App 内邮箱、密码及验证码提示。
- 修复首次设置中的子进程回收关机误报，以及服务切换登录时的端口复用误判。
- 收集 QEMU、FFmpeg 及其动态库，改为 App 内相对加载路径。
- macOS 图标仅调整圆角与透明边缘，保留原标识、文字和配色。
- 更新检查仅选择本 fork 的 macOS arm64 资源；Beta 请从 Releases 手动下载安装。

原始功能介绍与使用说明见 [上游 README 存档](docs/UPSTREAM-README.md)。
具体变更见 [CHANGELOG](CHANGELOG.md)。

## 从源码构建

以下工具仅构建机器需要；完成构建后的 App 不要求使用者安装 Python、Go 或 Rust。

```sh
git clone --branch macos https://github.com/EnderRayven/apmyx-gui-mac.git
cd apmyx-gui-mac

xcode-select --install
brew install python@3.12 go rust ffmpeg qemu

python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-macos-build.lock
python scripts/build_macos.py
```

输出为 `dist/apmyx.app`。构建阶段会下载 Python/Go/Rust 依赖及固定版本的 Wrapper
客体包；客体包按上游清单验证大小和 SHA-256。构建机器需要网络和充足磁盘空间。

完整说明见 [BUILD-MACOS.md](BUILD-MACOS.md)。CI 的 macOS 15 arm64 runner 仅用于
源码和 bridge 检查，不表示在本机以 macOS 27 Homebrew 工具打包的 App 支持 macOS 15。

## 验证状态

- 本地自动化测试：213 项通过，包含首次设置子进程回收和端口复用回归。
- 已安装 App：隔离 PATH 下完成依赖审核、界面渲染、Wrapper 安装/启停、首次设置到邮箱提示及取消。
- 实际下载：维护者已实测可下载；没有把这一结果扩大为所有音质、MV 和高级功能均已验收。
- 尚未完成：另一台干净 Mac 验收、完整功能矩阵、公开二进制分发授权核对与正式公证。

```sh
QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v
python scripts/check_macos_app.py --guest
```

测试及公开发布边界见 [验证记录](docs/VALIDATION.md)。

## 账号数据与问题反馈

配置和会话在 `~/Library/Application Support/apmyx/`，日志在 `~/Library/Logs/apmyx/`。
`session/data.img` 属于个人登录会话，不应提交到仓库或随安装包发布。
请勿在 Issues、日志附件或截图中提交密码、验证码、Token、API Key 或会话文件。

macOS 构建问题请提交至 [本 fork Issues](https://github.com/EnderRayven/apmyx-gui-mac/issues)，
并注明系统、架构、构建方式和复现步骤。

## 许可证与上游

项目沿用 [GPL-3.0](LICENSE)。原项目为 [rwnk-12/apmyx-gui](https://github.com/rwnk-12/apmyx-gui)，
本次适配基于提交 [`0303ee0`](https://github.com/rwnk-12/apmyx-gui/commit/0303ee01727bb5e499b8a41b3dee996d2aada80c)。
本项目与 Apple Inc. 无关联。

构建脚本使用的第三方组件各自保留其许可证和权利要求。公开分发自建二进制前，请核对
[第三方组件说明](THIRD_PARTY_NOTICES.md)，准备对应版本所需的源码与声明，并核对相关服务条款和授权要求。
