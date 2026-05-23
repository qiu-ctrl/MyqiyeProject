FROM docker.m.daocloud.io/python:3.11-slim

WORKDIR /app

# 配置 pip 镜像
ENV PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple/
ENV PIP_TRUSTED_HOST=mirrors.aliyun.com

# 先复制依赖文件
COPY requirements.txt .

# 使用清华镜像安装依赖（更快）
RUN pip install --no-cache-dir \
    --timeout 180 \
    --retries 10 \
    -r requirements.txt \
    -i https://pypi.tuna.tsinghua.edu.cn/simple \
    --trusted-host pypi.tuna.tsinghua.edu.cn \
    --trusted-host mirrors.aliyun.com

# 复制应用代码
COPY . .

EXPOSE 8000

CMD ["uvicorn", "app.routers.Fastapi:app", "--host", "0.0.0.0", "--port", "8000"]
