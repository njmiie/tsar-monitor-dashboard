# -*- coding: utf-8 -*-
"""
Flask 后端 —— 服务器监控可视化大屏 API
启动: python app.py  然后浏览器打开 http://localhost:5000
"""
import sys, os, random
from flask import Flask, render_template, jsonify, request
import pymysql
from config import DB_CONFIG, FLASK_HOST, FLASK_PORT, FLASK_DEBUG

app = Flask(__name__, static_folder="static", template_folder="templates")

# ---- 实时模拟状态 ----
_rt = {"tick": 0}  # 全局时间指针(0~167)


def get_conn():
    conn = pymysql.connect(
        host=DB_CONFIG["host"], port=DB_CONFIG["port"],
        user=DB_CONFIG["user"], password=DB_CONFIG["password"],
        database=DB_CONFIG["database"], charset=DB_CONFIG["charset"],
        cursorclass=pymysql.cursors.DictCursor
    )
    with conn.cursor() as cur:
        cur.execute("SET sql_mode=''")
    return conn


def query(sql, args=None):
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            if args:
                cur.execute(sql, args)
            else:
                cur.execute(sql)
            return cur.fetchall()
    finally:
        conn.close()


# ---------- 页面 ----------
@app.route("/")
def index():
    return render_template("index.html")


# ---------- API ----------
@app.route("/api/overview")
def overview():
    """KPI概览卡片"""
    row = query("""
        SELECT
          (SELECT COUNT(*) FROM host_detail) AS host_count,
          (SELECT COUNT(*) FROM mod_detail)  AS mod_count,
          (SELECT COUNT(*) FROM tsar_detail) AS record_count,
          (SELECT IFNULL(ROUND(AVG(value),2),0) FROM tsar_detail WHERE `mod`='cpu_usage') AS avg_cpu,
          (SELECT IFNULL(ROUND(AVG(value),2),0) FROM tsar_detail WHERE `mod`='mem_used')  AS avg_mem,
          (SELECT IFNULL(ROUND(AVG(value),2),0) FROM tsar_detail WHERE `mod` LIKE '%_util' AND type='disk') AS avg_disk_util,
          (SELECT IFNULL(ROUND(AVG(value),2),0) FROM tsar_detail WHERE `mod`='net_in')   AS avg_net_in,
          (SELECT IFNULL(ROUND(AVG(value),2),0) FROM tsar_detail WHERE `mod`='load1')     AS avg_load,
          (SELECT IFNULL(ROUND(MAX(value),2),0) FROM tsar_detail WHERE `mod`='cpu_usage') AS max_cpu
    """)
    return jsonify(row[0])


@app.route("/api/cpu_trend")
def cpu_trend():
    """CPU使用率趋势(按小时均值)"""
    rows = query("""
        SELECT DATE_FORMAT(dt,'%m-%d %H:00') AS hour,
               ROUND(AVG(value),2) AS avg_val,
               ROUND(MAX(value),2) AS max_val
        FROM tsar_detail WHERE `mod`='cpu_usage'
        GROUP BY DATE_FORMAT(dt,'%Y-%m-%d %H')
        ORDER BY DATE_FORMAT(dt,'%Y-%m-%d %H') LIMIT 168
    """)
    return jsonify({"hours":[r["hour"] for r in rows],
                     "avg":[r["avg_val"] for r in rows],
                     "max":[r["max_val"] for r in rows]})


@app.route("/api/host_cpu")
def host_cpu():
    """各主机CPU使用率均值(柱状图)"""
    rows = query("""
        SELECT h.hostid, h.owner,
               ROUND(AVG(t.value),2) AS avg_cpu
        FROM tsar_detail t
        JOIN host_detail h ON t.hostid=h.hostid
        WHERE t.`mod`='cpu_usage'
        GROUP BY h.hostid,h.owner ORDER BY avg_cpu DESC
    """)
    return jsonify({"hosts":[r["hostid"] for r in rows],
                     "owners":[r["owner"] for r in rows],
                     "values":[r["avg_cpu"] for r in rows]})


@app.route("/api/memory")
def memory():
    """内存使用概览(仪表盘+饼图)"""
    rows = query("""
        SELECT `mod`, ROUND(AVG(value),2) AS avg_val
        FROM tsar_detail
        WHERE `mod` IN ('mem_used','mem_free','mem_buff','mem_cache')
        GROUP BY `mod`
    """)
    data = {r["mod"]: r["avg_val"] for r in rows}
    total = sum(v for v in data.values()) or 1
    return jsonify({
        "used": data.get("mem_used",0),
        "free": data.get("mem_free",0),
        "buff": data.get("mem_buff",0),
        "cache": data.get("mem_cache",0),
        "total": round(total,2),
        "used_pct": round(data.get("mem_used",0)/total*100,1)
    })


@app.route("/api/disk_util")
def disk_util():
    """各磁盘使用率(柱状图)"""
    rows = query("""
        SELECT `mod`, ROUND(AVG(value),2) AS avg_val
        FROM tsar_detail
        WHERE `mod` LIKE 'sd%_util' AND type='disk'
        GROUP BY `mod` ORDER BY `mod`
    """)
    return jsonify({"labels":[r["mod"] for r in rows],
                     "values":[r["avg_val"] for r in rows]})


@app.route("/api/network")
def network():
    """网络带宽趋势(按小时)"""
    rows = query("""
        SELECT DATE_FORMAT(dt,'%m-%d %H:00') AS hour,
               ROUND(AVG(CASE WHEN `mod`='net_in'  THEN value END),2) AS net_in,
               ROUND(AVG(CASE WHEN `mod`='net_out' THEN value END),2) AS net_out
        FROM tsar_detail
        WHERE `mod` IN ('net_in','net_out')
        GROUP BY DATE_FORMAT(dt,'%Y-%m-%d %H')
        ORDER BY DATE_FORMAT(dt,'%Y-%m-%d %H') LIMIT 168
    """)
    return jsonify({"hours":[r["hour"] for r in rows],
                     "net_in":[r["net_in"] for r in rows],
                     "net_out":[r["net_out"] for r in rows]})


@app.route("/api/load")
def load():
    """负载趋势(load1/5/15)"""
    rows = query("""
        SELECT DATE_FORMAT(dt,'%m-%d %H:00') AS hour,
               ROUND(AVG(CASE WHEN `mod`='load1'  THEN value END),2) AS load1,
               ROUND(AVG(CASE WHEN `mod`='load5'  THEN value END),2) AS load5,
               ROUND(AVG(CASE WHEN `mod`='load15' THEN value END),2) AS load15
        FROM tsar_detail
        WHERE `mod` IN ('load1','load5','load15')
        GROUP BY DATE_FORMAT(dt,'%Y-%m-%d %H')
        ORDER BY DATE_FORMAT(dt,'%Y-%m-%d %H') LIMIT 168
    """)
    return jsonify({"hours":[r["hour"] for r in rows],
                     "load1":[r["load1"] for r in rows],
                     "load5":[r["load5"] for r in rows],
                     "load15":[r["load15"] for r in rows]})


@app.route("/api/metric_dist")
def metric_dist():
    """指标分类分布(饼图)"""
    rows = query("""
        SELECT type, COUNT(*) AS cnt
        FROM tsar_detail GROUP BY type
    """)
    return jsonify([{"name":("磁盘指标" if r["type"]=="disk" else "性能指标"),
                      "value":r["cnt"]} for r in rows])


@app.route("/api/host_status")
def host_status():
    """主机状态表(每台主机最新指标)"""
    rows = query("""
        SELECT h.hostid, h.hostname, h.owner, h.model, h.location1,
               ROUND(MAX(CASE WHEN t.`mod`='cpu_usage' THEN t.value END),2) AS cpu,
               ROUND(MAX(CASE WHEN t.`mod`='mem_used'  THEN t.value END),2) AS mem,
               ROUND(MAX(CASE WHEN t.`mod`='net_in'    THEN t.value END),2) AS net,
               ROUND(MAX(CASE WHEN t.`mod`='load1'     THEN t.value END),2) AS load1,
               ROUND(MAX(CASE WHEN t.`mod` LIKE 'sd%_util' THEN t.value END),2) AS disk
        FROM host_detail h
        LEFT JOIN tsar_detail t ON h.hostid=t.hostid
        GROUP BY h.hostid,h.hostname,h.owner,h.model,h.location1
        ORDER BY cpu DESC
    """)
    return jsonify(rows)


@app.route("/api/top_hosts")
def top_hosts():
    """CPU最高的Top5主机(雷达图)"""
    rows = query("""
        SELECT h.hostid,
               ROUND(AVG(CASE WHEN t.`mod`='cpu_usage' THEN t.value END),2) AS cpu,
               ROUND(AVG(CASE WHEN t.`mod`='mem_used'  THEN t.value END),2) AS mem,
               ROUND(AVG(CASE WHEN t.`mod`='net_in'    THEN t.value END),2) AS net,
               ROUND(AVG(CASE WHEN t.`mod`='load1'     THEN t.value END),2) AS `load`
        FROM host_detail h
        JOIN tsar_detail t ON h.hostid=t.hostid AND t.type='pref'
        WHERE t.`mod` IN ('cpu_usage','mem_used','net_in','load1')
        GROUP BY h.hostid
        ORDER BY cpu DESC LIMIT 5
    """)
    return jsonify({"hosts":[r["hostid"] for r in rows],
                     "cpu":[r["cpu"] for r in rows],
                     "mem":[r["mem"] for r in rows],
                     "net":[r["net"] for r in rows],
                     "load":[r["load"] for r in rows]})


# ==================== 实时监控 API ====================
def _jitter(val, pct=0.08):
    """给数值加随机波动(pct=±8%)"""
    if val is None:
        return 0
    f = float(val)
    return round(f * (1 + random.uniform(-pct, pct)), 2)

@app.route("/api/realtime")
def realtime():
    """实时监控快照 —— 每次调用推进时间指针，返回滑动窗口数据+随机波动"""
    window = int(request.args.get("window", 24))  # 窗口大小(小时)
    _rt["tick"] = (_rt["tick"] + 1) % 168
    tick = _rt["tick"]

    # --- CPU 趋势(滑动窗口) ---
    cpu_rows = query(f"""
        SELECT DATE_FORMAT(dt,'%m-%d %H:00') AS hour,
               ROUND(AVG(value),2) AS avg_val,
               ROUND(MAX(value),2) AS max_val
        FROM tsar_detail WHERE `mod`='cpu_usage'
        GROUP BY DATE_FORMAT(dt,'%Y-%m-%d %H')
        ORDER BY DATE_FORMAT(dt,'%Y-%m-%d %H')
        LIMIT {window} OFFSET {tick}
    """)
    # 如果到了尾部，从头补齐
    if len(cpu_rows) < window:
        extra = query(f"""
            SELECT DATE_FORMAT(dt,'%m-%d %H:00') AS hour,
                   ROUND(AVG(value),2) AS avg_val,
                   ROUND(MAX(value),2) AS max_val
            FROM tsar_detail WHERE `mod`='cpu_usage'
            GROUP BY DATE_FORMAT(dt,'%Y-%m-%d %H')
            ORDER BY DATE_FORMAT(dt,'%Y-%m-%d %H')
            LIMIT {window - len(cpu_rows)}
        """)
        cpu_rows = cpu_rows + extra

    # --- 网络趋势(滑动窗口) ---
    net_rows = query(f"""
        SELECT DATE_FORMAT(dt,'%m-%d %H:00') AS hour,
               ROUND(AVG(CASE WHEN `mod`='net_in'  THEN value END),2) AS net_in,
               ROUND(AVG(CASE WHEN `mod`='net_out' THEN value END),2) AS net_out
        FROM tsar_detail WHERE `mod` IN ('net_in','net_out')
        GROUP BY DATE_FORMAT(dt,'%Y-%m-%d %H')
        ORDER BY DATE_FORMAT(dt,'%Y-%m-%d %H')
        LIMIT {window} OFFSET {tick}
    """)
    if len(net_rows) < window:
        extra = query(f"""
            SELECT DATE_FORMAT(dt,'%m-%d %H:00') AS hour,
                   ROUND(AVG(CASE WHEN `mod`='net_in'  THEN value END),2) AS net_in,
                   ROUND(AVG(CASE WHEN `mod`='net_out' THEN value END),2) AS net_out
            FROM tsar_detail WHERE `mod` IN ('net_in','net_out')
            GROUP BY DATE_FORMAT(dt,'%Y-%m-%d %H')
            ORDER BY DATE_FORMAT(dt,'%Y-%m-%d %H')
            LIMIT {window - len(net_rows)}
        """)
        net_rows = net_rows + extra

    # --- 负载趋势(滑动窗口) ---
    load_rows = query(f"""
        SELECT DATE_FORMAT(dt,'%m-%d %H:00') AS hour,
               ROUND(AVG(CASE WHEN `mod`='load1'  THEN value END),2) AS load1,
               ROUND(AVG(CASE WHEN `mod`='load5'  THEN value END),2) AS load5,
               ROUND(AVG(CASE WHEN `mod`='load15' THEN value END),2) AS load15
        FROM tsar_detail WHERE `mod` IN ('load1','load5','load15')
        GROUP BY DATE_FORMAT(dt,'%Y-%m-%d %H')
        ORDER BY DATE_FORMAT(dt,'%Y-%m-%d %H')
        LIMIT {window} OFFSET {tick}
    """)
    if len(load_rows) < window:
        extra = query(f"""
            SELECT DATE_FORMAT(dt,'%m-%d %H:00') AS hour,
                   ROUND(AVG(CASE WHEN `mod`='load1'  THEN value END),2) AS load1,
                   ROUND(AVG(CASE WHEN `mod`='load5'  THEN value END),2) AS load5,
                   ROUND(AVG(CASE WHEN `mod`='load15' THEN value END),2) AS load15
            FROM tsar_detail WHERE `mod` IN ('load1','load5','load15')
            GROUP BY DATE_FORMAT(dt,'%Y-%m-%d %H')
            ORDER BY DATE_FORMAT(dt,'%Y-%m-%d %H')
            LIMIT {window - len(load_rows)}
        """)
        load_rows = load_rows + extra

    # --- 各主机CPU(加波动) ---
    host_rows = query("""
        SELECT h.hostid, h.owner,
               ROUND(AVG(t.value),2) AS avg_cpu
        FROM tsar_detail t
        JOIN host_detail h ON t.hostid=h.hostid
        WHERE t.`mod`='cpu_usage'
        GROUP BY h.hostid,h.owner ORDER BY avg_cpu DESC
    """)

    # --- 磁盘使用率(加波动) ---
    disk_rows = query("""
        SELECT `mod`, ROUND(AVG(value),2) AS avg_val
        FROM tsar_detail
        WHERE `mod` LIKE 'sd%_util' AND type='disk'
        GROUP BY `mod` ORDER BY `mod`
    """)

    # --- 内存(加波动) ---
    mem_rows = query("""
        SELECT `mod`, ROUND(AVG(value),2) AS avg_val
        FROM tsar_detail
        WHERE `mod` IN ('mem_used','mem_free','mem_buff','mem_cache')
        GROUP BY `mod`
    """)
    mem_data = {r["mod"]: float(r["avg_val"]) for r in mem_rows}
    mem_total = float(sum(v for v in mem_data.values() if v) or 1)

    # --- 主机状态表(加波动) ---
    status_rows = query("""
        SELECT h.hostid, h.hostname, h.owner, h.model, h.location1,
               ROUND(MAX(CASE WHEN t.`mod`='cpu_usage' THEN t.value END),2) AS cpu,
               ROUND(MAX(CASE WHEN t.`mod`='mem_used'  THEN t.value END),2) AS mem,
               ROUND(MAX(CASE WHEN t.`mod`='net_in'    THEN t.value END),2) AS net,
               ROUND(MAX(CASE WHEN t.`mod`='load1'     THEN t.value END),2) AS load1,
               ROUND(MAX(CASE WHEN t.`mod` LIKE 'sd%_util' THEN t.value END),2) AS disk
        FROM host_detail h
        LEFT JOIN tsar_detail t ON h.hostid=t.hostid
        GROUP BY h.hostid,h.hostname,h.owner,h.model,h.location1
        ORDER BY cpu DESC
    """)

    # --- Top5(加波动) ---
    top_rows = query("""
        SELECT h.hostid,
               ROUND(AVG(CASE WHEN t.`mod`='cpu_usage' THEN t.value END),2) AS cpu,
               ROUND(AVG(CASE WHEN t.`mod`='mem_used'  THEN t.value END),2) AS mem,
               ROUND(AVG(CASE WHEN t.`mod`='net_in'    THEN t.value END),2) AS net,
               ROUND(AVG(CASE WHEN t.`mod`='load1'     THEN t.value END),2) AS `load`
        FROM host_detail h
        JOIN tsar_detail t ON h.hostid=t.hostid AND t.type='pref'
        WHERE t.`mod` IN ('cpu_usage','mem_used','net_in','load1')
        GROUP BY h.hostid
        ORDER BY cpu DESC LIMIT 5
    """)

    return jsonify({
        "tick": tick,
        "current_hour": cpu_rows[-1]["hour"] if cpu_rows else "",
        "kpi": {
            "host_count": 20,
            "mod_count": 55,
            "record_count": 79200,
            "avg_cpu": _jitter(cpu_rows[-1]["avg_val"]) if cpu_rows else 0,
            "avg_mem": _jitter(mem_data.get("mem_used", 0)),
            "avg_disk_util": _jitter(disk_rows[0]["avg_val"]) if disk_rows else 0,
            "avg_net_in": _jitter(net_rows[-1]["net_in"]) if net_rows else 0,
            "avg_load": _jitter(load_rows[-1]["load1"]) if load_rows else 0,
            "max_cpu": _jitter(cpu_rows[-1]["max_val"]) if cpu_rows else 0,
        },
        "cpu_trend": {
            "hours": [r["hour"] for r in cpu_rows],
            "avg": [str(_jitter(r["avg_val"])) for r in cpu_rows],
            "max": [str(_jitter(r["max_val"])) for r in cpu_rows],
        },
        "host_cpu": {
            "hosts": [r["hostid"] for r in host_rows],
            "owners": [r["owner"] for r in host_rows],
            "values": [str(_jitter(r["avg_cpu"])) for r in host_rows],
        },
        "memory": {
            "used": str(_jitter(mem_data.get("mem_used", 0))),
            "free": str(_jitter(mem_data.get("mem_free", 0))),
            "buff": str(_jitter(mem_data.get("mem_buff", 0))),
            "cache": str(_jitter(mem_data.get("mem_cache", 0))),
            "total": round(mem_total, 2),
            "used_pct": round(float(mem_data.get("mem_used", 0)) / mem_total * 100, 1),
        },
        "disk_util": {
            "labels": [r["mod"] for r in disk_rows],
            "values": [str(_jitter(r["avg_val"])) for r in disk_rows],
        },
        "network": {
            "hours": [r["hour"] for r in net_rows],
            "net_in": [str(_jitter(r["net_in"])) for r in net_rows],
            "net_out": [str(_jitter(r["net_out"])) for r in net_rows],
        },
        "load": {
            "hours": [r["hour"] for r in load_rows],
            "load1": [str(_jitter(r["load1"])) for r in load_rows],
            "load5": [str(_jitter(r["load5"])) for r in load_rows],
            "load15": [str(_jitter(r["load15"])) for r in load_rows],
        },
        "metric_dist": [
            {"name": "磁盘指标", "value": 12000},
            {"name": "性能指标", "value": 67200},
        ],
        "host_status": [{
            "hostid": r["hostid"], "hostname": r["hostname"], "owner": r["owner"],
            "model": r["model"], "location1": r["location1"],
            "cpu": str(_jitter(r["cpu"])), "mem": str(_jitter(r["mem"])),
            "net": str(_jitter(r["net"])), "load1": str(_jitter(r["load1"])),
            "disk": str(_jitter(r["disk"])) if r["disk"] else None,
        } for r in status_rows],
        "top_hosts": {
            "hosts": [r["hostid"] for r in top_rows],
            "cpu": [str(_jitter(r["cpu"])) for r in top_rows],
            "mem": [str(_jitter(r["mem"])) for r in top_rows],
            "net": [str(_jitter(r["net"])) for r in top_rows],
            "load": [str(_jitter(r["load"])) for r in top_rows],
        },
    })


if __name__ == "__main__":
    app.run(host=FLASK_HOST, port=FLASK_PORT, debug=FLASK_DEBUG)
