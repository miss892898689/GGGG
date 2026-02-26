# 部署指南 (Deployment Guide)

这个项目已经配置为支持 Docker 部署，您可以将其部署到任何支持 Docker 的云平台（如 Render, Railway, Fly.io, 阿里云, 腾讯云等）。

## 方式一：使用 Docker 部署（推荐）

项目根目录下已经包含了 `Dockerfile`，它会同时构建前端（React）和后端（Python），并将其打包成一个镜像。

### 1. 本地构建并运行（测试）

确保您安装了 Docker，然后在项目根目录下运行：

```bash
# 构建镜像
docker build -t stock-app .

# 运行容器 (映射端口 8000)
docker run -p 8000:8000 stock-app
```

访问 `http://localhost:8000` 即可看到网站。

### 2. 部署到云平台 (以 Render 为例)

1.  将代码推送到 GitHub。
2.  注册并登录 [Render](https://render.com/)。
3.  点击 "New +" -> "Web Service"。
4.  连接您的 GitHub 仓库。
5.  Render 会自动检测到 `Dockerfile`。
6.  选择免费计划 (Free)，点击 "Create Web Service"。
7.  部署完成后，Render 会分配一个 HTTPS 域名（例如 `https://your-app.onrender.com`），您可以在任何地方访问。

**注意数据持久化**：
默认情况下，`data.json` 存储在容器内部。如果容器重启（云平台通常会每天重启或休眠），数据会重置。
- 如果需要保存数据，请使用支持 "Persistent Disk" (持久化磁盘) 的服务（Render 付费版支持，Railway 支持 Volume）。
- 或者修改代码将数据保存到云数据库（如 MongoDB Atlas, PostgreSQL 等）。

## 方式二：传统服务器部署 (VPS)

如果您有一台云服务器（如阿里云 ECS），可以手动部署：

1.  **安装环境**：
    - Python 3.9+
    - Node.js 18+
    - Nginx (可选，用于反向代理)

2.  **构建前端**：
    ```bash
    cd frontend
    npm install
    npm run build
    # 构建产物在 frontend/dist 目录
    ```

3.  **运行后端**：
    ```bash
    cd backend
    # 确保 server.py 能找到 dist 目录 (将 dist 复制到 backend/dist)
    cp -r ../frontend/dist ./dist
    
    # 后台运行
    nohup python server.py &
    ```

4.  **配置防火墙**：确保服务器开放了 8000 端口（或您配置的端口）。

## 配置说明

- **端口**：后端默认监听 `8000` 端口，可以通过环境变量 `PORT` 修改。
- **数据文件**：数据存储在 `backend/data.json`。

## 统一端口架构（开发环境）

- 目标：对外仅暴露一个端口 `8000`。前端开发服务器运行在 `8000`，所有 `/api` 请求自动代理到后端 `8001`。
- 启动方式：
  - 在 Windows PowerShell 中执行：`.\scripts\start-dev-unified.ps1`
  - 该脚本会在后台启动后端（端口 `8001`），并在前端启动 Vite 开发服务器（端口 `8000`）。
- 配置文件：
  - `frontend/vite.config.js` 已设置 `server.port = 8000`，并将 `/api` 代理到 `http://localhost:8001`。

## 统一端口架构（生产环境）

- 目标：后端服务器统一对外暴露 `8000`，同时作为静态文件服务器提供前端构建产物。
- 启动方式：
  - 在 Windows PowerShell 中执行：`.\scripts\build-and-start-prod.ps1`
  - 该脚本会自动构建前端（确保版本一致），将 `frontend/dist` 拷贝到 `backend/dist`，随后以端口 `8000` 启动后端。
- Docker 部署：
  - 项目已提供 `Dockerfile`，构建产物会自动复制到镜像中的 `/app/dist`，容器对外暴露单端口 `8000`。
