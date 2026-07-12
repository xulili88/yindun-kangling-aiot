# GitHub 仓库创建和推送

GitHub 用户名：`xulili88`

建议仓库名：

```text
yindun-kangling-aiot
```

建议说明：

```text
ESP32-C5 based non-contact AIoT elderly monitoring prototype for IoT design contest.
```

## 方式一：网页创建仓库

1. 打开 GitHub，登录 `xulili88`。
2. 右上角 `+`，选择 `New repository`。
3. Repository name 填：

```text
yindun-kangling-aiot
```

4. 选择 Public 或 Private。
5. 不要勾选 `Add a README file`，本地仓库已经有 README。
6. 创建后，在本地 `E:\iot` 执行：

```powershell
git remote add origin https://github.com/xulili88/yindun-kangling-aiot.git
git push -u origin main
```

## 方式二：安装 GitHub CLI 后创建

安装 GitHub CLI：

```powershell
winget install -e --id GitHub.cli
```

登录：

```powershell
gh auth login
```

在 `E:\iot` 目录下创建远程仓库并推送：

```powershell
gh repo create xulili88/yindun-kangling-aiot --public --source . --remote origin --push
```

如果要创建私有仓库，把 `--public` 改成 `--private`。

## 当前本地仓库状态

本地仓库已经初始化，默认分支为 `main`，初始提交为：

```text
Initialize ESP32-C5 AIoT project plan
```

