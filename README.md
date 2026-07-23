# SmartHome AI 产品版

基于 PySide6、OpenCV 和 MediaPipe 的 Windows 桌面应用。界面提供实时摄像头画面、21 点手部骨架、空间房间选择、手势状态、三房间灯光状态和操作日志。

## 运行

在项目目录中执行：

```powershell
.\v1\Scripts\python.exe main.py
```

如果虚拟环境不在项目内：

```powershell
python main.py
```

手势规范：点赞开启、张开手掌关闭、OK 手势确认。手势需保持约 4 帧。

## 打包为 Windows 应用

运行下面一条命令即可。脚本会自动安装并验证 PySide6、OpenCV、MediaPipe、NumPy、Pillow 和 PyInstaller，然后重新打包：

```powershell
.\build.ps1
```

如果 PowerShell 阻止脚本运行：

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1
```

结果位于 `dist\SmartHomeAI\SmartHomeAI.exe`。请保留并复制整个 `dist\SmartHomeAI` 文件夹，因为 exe 运行时需要同目录下的依赖文件。默认使用文件夹模式，启动更稳定，也更适合 MediaPipe。

## 后续连接 STM32

仅需在 `device.py` 的 `set_light()` 中增加串口发送逻辑，视觉线程和界面无需重写。
