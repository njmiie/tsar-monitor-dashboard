# TSAR Monitor Dashboard · 服务器监控数据可视化大屏

> 数据建模生产实习 · 基于 `host_detail` / `mod_detail` / `disk_tsar` / `pref_tsar` 四张表，从原始数据加工入库到 MySQL，开发响应式可视化大屏（PC + 移动端），支持实时刷新与多速率切换。

[![Python](https://img.shields.io/badge/Python-3.13-blue.svg)](https://www.python.org/) [![Flask](https://img.shields.io/badge/Flask-3.x-green.svg)](https://flask.palletsprojects.com/) [![MySQL](https://img.shields.io/badge/MySQL-8.0-orange.svg)](https://www.mysql.com/) [![ECharts](https://img.shields.io/badge/ECharts-5.4-red.svg)](https://echarts.apache.org/)

---

## 📸 效果截图

### PC 端（1280×720）

**大屏上半部分 · KPI 卡片 + CPU/内存/磁盘/网络图表**
![PC Top](screenshots/pc-dashboard-top.png)

**大屏下半部分 · 负载/雷达图/主机状态表**
![PC Bottom](screenshots/pc-dashboard-bottom.png)

### 移动端（响应式自适应）

**KPI 卡片 · 单列堆叠**
![Mobile KPI](screenshots/mobile-kpi-cards.jpg)

**图表区 · 自适应缩放**
![Mobile Charts](screenshots/mobile-charts.jpg)

**内存/磁盘/网络图表**
![Mobile Detail 1](screenshots/mobile-detail-1.jpg)

**负载趋势/雷达图/主机状态表**
![Mobile Detail 2](screenshots/mobile-detail-2.jpg)

---

## ✨ 核心特性

| 模块 | 能力 |
|------|------|
| **数据加工** | 解析 4 个 `.dat` 原始数据文件，毫秒时间戳 → `datetime`，自动建库建表，零数据丢失导入 |
| **数据建模** | 3NF 范式：`host_detail`（20 台主机）× `mod_detail`（55 个指标）× `tsar_detail`（7.9 万条采集记录）|
| **可视化** | 10 个 ECharts 图表：KPI 卡片、CPU 趋势、各主机 CPU 对比、内存仪表盘、磁盘柱状图、网络带宽、负载、雷达图、Top 主机状态表 |
| **实时刷新** | 滑动时间窗口（24 小时）+ ±8% 随机波动模拟真实监控；KPI 数字过渡动画 |
| **交互控制** | 顶部控制栏：暂停/恢复 + 1s/3s/5s 切换刷新频率 + 进度条倒计时 |
| **多端适配** | PC（>768px）网格布局；移动端（≤768px）单列堆叠，图表自动缩放 |
| **响应式访问** | Flask 绑定 `0.0.0.0:5000`，手机连同 WiFi 即可访问 `http://电脑IP:5000` |

---

## 🏗️ 技术栈

```
后端:  Python 3.13 · Flask 3.x · PyMySQL · pandas
数据库: MySQL 8.0  (数据库: tsar_monitor)
前端:  原生 HTML/CSS/JS · ECharts 5.4  (CDN)
可视化: 9 个图表 + 1 个状态表
数据量: 20 主机 × 55 指标 × 7天 × 24小时 ≈ 7.9 万条
```

---

## 📁 项目结构

```
dashboard/
├── README.md                ← 本文件
├── .gitignore               ← 忽略 __pycache__ 等
├── .gitattributes           ← 大型 .dat 文件用 LFS
├── config.py                ← 数据库配置(改密码/或环境变量)
├── schema_mysql.sql         ← MySQL 建库建表脚本
├── import_data.py           ← 数据加工导入脚本
├── app.py                   ← Flask 后端 + 10 个 API
├── templates/
│   └── index.html           ← 大屏前端页面
├── static/
│   ├── css/dashboard.css    ← 响应式样式 (PC + 移动端)
│   └── js/dashboard.js      ← ECharts 图表逻辑 + 实时刷新
└── screenshots/             ← README 引用截图
    ├── pc-dashboard-top.png
    ├── pc-dashboard-bottom.png
    ├── mobile-kpi-cards.jpg
    ├── mobile-charts.jpg
    ├── mobile-detail-1.jpg
    └── mobile-detail-2.jpg
```

---

## 🚀 快速开始

### 1. 准备环境

```bash
# Python 3.13+  (推荐用 venv 隔离)
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS / Linux:
source venv/bin/activate

# 安装依赖
pip install flask pymysql pandas
```

> ⚠️ 大数据文件 (`*.dat`) 较大，使用 Git LFS 管理：
> ```bash
> git lfs install
> git lfs track "*.dat"
> git add .gitattributes
> ```

### 2. 启动 MySQL 并准备数据

```bash
# 启动 MySQL 服务 (Windows)
net start MySQL

# 在项目根目录放好原始数据 (如: D3数据建模作业资料/)
# 文件清单:
#   host_detail.dat    主机花名册 (20 行)
#   mod_detail.dat     指标字典 (55 行)
#   disk_tsar.dat      磁盘指标采集明细
#   pref_tsar.dat      性能指标采集明细
```

### 3. 修改数据库配置

打开 `config.py`，**任选一种** 方式配置密码：

```python
# 方式 A: 直接改 password 字段
DB_CONFIG = {
    ...
    "password": "你的MySQL密码",   # ← 改这里
    ...
}
```

或者更安全的方式 - **环境变量**（推荐，密码不进 git）：

```bash
# Windows
set MYSQL_PASSWORD=你的密码

# macOS / Linux
export MYSQL_PASSWORD=你的密码
```

确认 `DATA_DIR` 指向你的 `.dat` 文件所在目录：
```python
DATA_DIR = r"D3数据建模作业资料"   # ← 改成你的路径
```

### 4. 导入数据（首次运行）

```bash
python import_data.py
```

输出示例：
```
[*] 开始导入  数据源: D3数据建模作业资料
[1/4] 执行建库脚本...                  ✓
[2/4] 导入 host_detail.dat ...         ✓ 20 行
[3/4] 导入 mod_detail.dat ...          ✓ 55 行
[4/4] 导入 disk_tsar.dat + pref_tsar.dat
       - disk 导入 19,800 行
       - pref 导入 59,400 行
[5/5] 验证外键完整性...                ✓ 0 孤立记录
[*] 总耗时 12.4s
```

### 5. 启动大屏

```bash
python app.py
```

浏览器打开：**http://localhost:5000**

手机访问：**`http://电脑IP:5000`** （电脑和手机连同一个 WiFi 即可）

---

## 🔌 API 端点

| 路径 | 说明 | 用于图表 |
|------|------|----------|
| `GET /api/overview` | 整体概览（主机数/指标数/记录数/均值/峰值）| KPI 卡片 |
| `GET /api/cpu_trend` | CPU 使用率 7 天×24 小时趋势 | CPU 折线图 |
| `GET /api/host_cpu` | 20 台主机 CPU 平均值对比 | 柱状图 |
| `GET /api/memory` | 内存各指标分布 + 总使用率 | 仪表盘 + 饼图 |
| `GET /api/disk_util` | 5 个磁盘 (sda~sde) 利用率 | 柱状图 |
| `GET /api/network` | 网络入站/出站趋势 (MB/s) | 折线图 |
| `GET /api/load` | 1/5/15 分钟系统负载趋势 | 三线图 |
| `GET /api/metric_dist` | 性能/磁盘指标分布 | 饼图 |
| `GET /api/host_status` | 所有主机 CPU/内存/网络/负载/磁盘汇总 | 状态表 |
| `GET /api/top_hosts` | CPU Top 5 主机多维数据 | 雷达图 |
| `GET /api/realtime?window=N` | **实时数据 API**，滑动窗口 + 随机波动 | 全部 |

---

## 📊 数据模型

### ER 关系

```
host_detail (20) ──1:N── tsar_detail (79,200)
    ↑ hostid                    ↑ hostid
                                │
mod_detail (55)  ──1:N── tsar_detail
    ↑ mod                       ↑ mod
```

3 张表通过 `hostid` 和 `mod` 两个外键关联，形成"花名册 + 流水账"经典结构。

### 关键表结构

```sql
CREATE TABLE host_detail (   -- 主机花名册
    hostid     VARCHAR(20) PRIMARY KEY,   -- 主机编号
    hostname   VARCHAR(50),               -- 主机名
    owner      VARCHAR(20),               -- 负责人
    model      VARCHAR(50),               -- 服务器型号
    location1  VARCHAR(50),               -- 一级机房
    location2  VARCHAR(50)                -- 二级位置
);

CREATE TABLE mod_detail (    -- 指标字典
    `mod`  VARCHAR(50) PRIMARY KEY,       -- 指标代码 (反引号, MySQL保留字)
    type   VARCHAR(10),                   -- disk / pref
    `desc` VARCHAR(100),                  -- 中文说明
    unit   VARCHAR(20),                   -- 单位
    tag    VARCHAR(50)                    -- 指标分类
);

CREATE TABLE tsar_detail (   -- 采集流水
    id     BIGINT AUTO_INCREMENT PRIMARY KEY,
    ts     BIGINT,                        -- 毫秒时间戳
    hostid VARCHAR(20),  FOREIGN KEY → host_detail,
    type   VARCHAR(10),                   -- disk / pref
    `mod`  VARCHAR(50),  FOREIGN KEY → mod_detail,
    value  DECIMAL(20,4),                 -- 采集值
    tag    VARCHAR(50),
    dt     DATETIME,                      -- 解析后的时间
    INDEX idx_dt (dt)                     -- 加速时间范围查询
);
```

---

## 🎨 前端亮点

- **暗色科技风** · 渐变背景 + 玻璃拟态卡片 + 流光边框动画
- **LIVE 指示灯** · 顶部红点呼吸闪烁，状态感强
- **数字滚动动画** · KPI 数字使用 `requestAnimationFrame` 插值过渡，不是直接跳变
- **多速率切换** · 1s / 3s / 5s 三档刷新频率
- **移动端响应式** · `@media (max-width: 768px)` 自动单列堆叠，图表自动 resize
- **零框架** · 仅引入 ECharts 一个 CDN 依赖，轻量快速

---

## ⚙️ 配置项 (`config.py`)

| 字段 | 默认值 | 说明 |
|------|--------|------|
| `DB_CONFIG.host` | `127.0.0.1` | MySQL 主机 |
| `DB_CONFIG.port` | `3306` | MySQL 端口 |
| `DB_CONFIG.user` | `root` | MySQL 用户名 |
| `DB_CONFIG.password` | 环境变量或占位符 | MySQL 密码 |
| `DB_CONFIG.database` | `tsar_monitor` | 库名 |
| `DATA_DIR` | (本地路径) | `.dat` 原始数据目录 |
| `FLASK_HOST` | `0.0.0.0` | `0.0.0.0` 表示允许外部访问 |
| `FLASK_PORT` | `5000` | HTTP 端口 |
| `FLASK_DEBUG` | `True` | 调试模式（生产环境请设 `False`）|

---

## 🐛 常见问题

**Q1. 移动端打不开？**
- 确认电脑和手机连同一个 WiFi
- 确认 Flask 启动时 `FLASK_HOST="0.0.0.0"`（允许外部连接）
- Windows 防火墙可能拦截 → 关闭防火墙或放行 5000 端口

**Q2. `import_data.py` 报 `'mod'` 语法错误？**
- 字段 `mod` 是 MySQL 保留字，已用反引号处理；如果仍报错，检查 SQL 是否带了反引号

**Q3. 大屏加载慢？**
- ECharts 从 CDN 加载；离线环境请把 `echarts.min.js` 下载到 `static/js/`
- `FLASK_DEBUG=True` 时 Flask 会自动重载；生产环境建议关掉

**Q4. `git push` 提示文件太大？**
- `.dat` 文件超过 100MB 时 GitHub 会拒绝；项目已配 `.gitattributes` 用 Git LFS
- 安装 `git-lfs` 后 `git lfs install && git lfs track "*.dat"`

---

## 📝 License

仅用于学习与教学。

## 🙏 致谢

- 阿里 `tsar` —— Linux 服务器监控工具
- Apache ECharts —— 数据可视化图表库
- Flask —— 轻量 Python Web 框架
