# 38　把项目交到另一台电脑上

朋友拿到你的文件，运行后却出现 No module named fastapi。你有一个已经配置好的环境，他只有源代码。交付需要列清运行条件，明确数据放在哪里，再提供一条能判断是否成功的路径。

## 先用干净环境做一遍

用项目的一个新副本进行实验。保留原开发目录和数据库。在新目录打开终端，以下是 Windows 的示例，其他系统沿用第 17 课路径。不要把原电脑的 .venv 打包带走。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m uvicorn weekend.main:app --port 8002
```

服务保持运行。打开 `http://127.0.0.1:8002/`。若原服务也在同一台机器上，请使用独立浏览器会话，Cookie 不按端口隔离。检查首页、免费筛选、报名、重启后刷新、取消以及“如何退订”。这组简短的检查叫冒烟测试。清单固定了直接依赖的版本，间接依赖仍可能改变，准备持续交付时还应锁定并验证完整依赖集合。

## 选做，使用容器交付

已有运行中的 Docker 和 Linux 容器环境时，可以把代码与依赖打包成镜像。容器是由镜像启动的进程环境。仓库根目录里的 Dockerfile 如下。

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY weekend/ ./weekend/
RUN mkdir /data && chown 10001:10001 /data
ENV WEEKEND_DB=/data/weekend.sqlite3 PYTHONDONTWRITEBYTECODE=1
USER 10001:10001
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "weekend.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

构建先复制依赖清单，源代码变化时可以复用安装层。运行时使用普通用户，数据库放在 /data。容器里的 0.0.0.0 让请求能从容器网络到达服务，下面启动命令只把端口映射到本机回环地址。

```sh
docker build -t weekend:lesson .
docker volume create weekend-lessons
docker run --rm --name weekend-demo -p 127.0.0.1:8003:8000 -v weekend-lessons:/data weekend:lesson
```

访问 `http://127.0.0.1:8003/`，报名一次。在另一个终端运行 `docker stop weekend-demo`，再重复最后一条 run 命令。应该仍能看到报名。[命名卷](https://docs.docker.com/engine/storage/volumes/)把数据库生命周期和容器分开。这里不接模型，容器里的 127.0.0.1 指向容器自己。

## 两种网站别混淆

教材阅读站由 `npm run docs:build` 生成静态文件，放在静态托管服务可以阅读。报名网站需要 Python 进程和持久磁盘。只上传 HTML 不会让数据库接口也开始工作。仓库的 Pages 工作流只面向教材。

## 练习

首页能打开，但报名失败。列出排查顺序。若准备面向陌生用户收费，目前还缺哪些条件？

<details>
<summary>做完再看参考解法</summary>

打开 Network，确认 GET 是否拿到凭证，PUT 是否有正确的路径和请求头。403 查凭证与头，409 看是否已满，503 对照服务器日志、数据目录权限和磁盘状态。演示站不能接收真实付费报名。实际公开运营前还要解决持久身份、找回与权限、传输加密、滥用限制、数据保留、支付对账和故障处置。不要通过把调试服务直接放到公网来试用。

</details>
