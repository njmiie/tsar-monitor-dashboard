# -*- coding: utf-8 -*-
"""
数据导入脚本：读取 .dat 文件 → 解析时间戳 → 批量写入 MySQL
用法: python import_data.py
"""
import os, sys, time
import pandas as pd
import pymysql
from datetime import datetime, timezone, timedelta
from config import DB_CONFIG, DATA_DIR

TZ = timezone(timedelta(hours=8))  # 东八区
SCHEMA_FILE = os.path.join(os.path.dirname(__file__), "schema_mysql.sql")

def log(msg):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")

def run_schema(cursor):
    """执行建库SQL"""
    with open(SCHEMA_FILE, encoding="utf-8") as f:
        sql = f.read()
    # 按分号拆分逐条执行，去掉注释行
    for stmt in sql.split(";"):
        # 去掉 -- 开头的注释行
        lines = [ln for ln in stmt.split("\n") if not ln.strip().startswith("--")]
        stmt = "\n".join(lines).strip()
        if stmt:
            cursor.execute(stmt)
    log("建库完成: tsar_monitor + 3张表")

def import_host(cursor):
    """导入主机表"""
    df = pd.read_csv(os.path.join(DATA_DIR, "host_detail.dat"), sep="\t", dtype=str)
    df = df.fillna("")  # 空值 → 空字符串
    rows = [tuple(r) for r in df.values.tolist()]
    cursor.executemany(
        "INSERT INTO host_detail (hostid,hostname,owner,model,location1,location2) VALUES (%s,%s,%s,%s,%s,%s)",
        rows
    )
    log(f"host_detail 导入 {len(rows)} 行")
    return len(rows)

def import_mod(cursor):
    """导入指标字典表"""
    df = pd.read_csv(os.path.join(DATA_DIR, "mod_detail.dat"), sep="\t", dtype=str)
    df = df.fillna("")  # 空值 → 空字符串
    rows = [tuple(r) for r in df.values.tolist()]
    cursor.executemany(
        "INSERT INTO mod_detail (`mod`,type,`desc`,unit,tag) VALUES (%s,%s,%s,%s,%s)",
        rows
    )
    log(f"mod_detail 导入 {len(rows)} 行")
    return len(rows)

def import_tsar(cursor, filename, dtype):
    """导入采集明细表(disk或pref)"""
    df = pd.read_csv(os.path.join(DATA_DIR, filename), sep="\t", dtype=str)
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    # 毫秒时间戳 → datetime
    dts = pd.to_datetime(df["ts"].astype("int64"), unit="ms", utc=True).dt.tz_convert(TZ).dt.tz_localize(None)
    rows = []
    for i in range(len(df)):
        rows.append((
            int(df.iloc[i]["ts"]),          # ts (毫秒)
            df.iloc[i]["hostid"],            # hostid
            df.iloc[i]["type"],              # type
            df.iloc[i]["mod"],               # mod
            float(df.iloc[i]["value"]) if pd.notna(df.iloc[i]["value"]) else None,  # value
            df.iloc[i]["tag"] if pd.notna(df.iloc[i]["tag"]) else None,  # tag
            dts.iloc[i].to_pydatetime(),     # dt (解析后时间)
        ))
    # 分批插入，每批5000条
    batch = 5000
    total = 0
    for i in range(0, len(rows), batch):
        chunk = rows[i:i+batch]
        cursor.executemany(
            "INSERT INTO tsar_detail (ts,hostid,type,`mod`,value,tag,dt) VALUES (%s,%s,%s,%s,%s,%s,%s)",
            chunk
        )
        total += len(chunk)
        log(f"  {dtype} 已导入 {total}/{len(rows)}")
    log(f"{filename} 导入完成: {len(rows)} 行")
    return len(rows)

def verify(cursor):
    """验证数据完整性"""
    cursor.execute("SELECT (SELECT COUNT(*) FROM host_detail),(SELECT COUNT(*) FROM mod_detail),(SELECT COUNT(*) FROM tsar_detail)")
    h, m, t = cursor.fetchone()
    log(f"验证: host_detail={h}, mod_detail={m}, tsar_detail={t}")
    cursor.execute("SELECT MIN(dt),MAX(dt) FROM tsar_detail")
    mn, mx = cursor.fetchone()
    log(f"时间范围: {mn} ~ {mx}")
    # 外键完整性
    cursor.execute("SELECT COUNT(*) FROM tsar_detail t LEFT JOIN host_detail h ON t.hostid=h.hostid WHERE h.hostid IS NULL")
    bad = cursor.fetchone()[0]
    log(f"孤立外键记录(hostid): {bad} 条")
    return h, m, t

def main():
    pw = DB_CONFIG["password"]
    if not pw or "密码" in pw:
        log("ERROR: 请先在 config.py 中填写 MySQL 密码!")
        sys.exit(1)
    t0 = time.time()
    conn = pymysql.connect(
        host=DB_CONFIG["host"], port=DB_CONFIG["port"],
        user=DB_CONFIG["user"], password=pw, charset=DB_CONFIG["charset"],
        autocommit=False
    )
    try:
        with conn.cursor() as cur:
            run_schema(cur)
            import_host(cur)
            import_mod(cur)
            import_tsar(cur, "disk_tsar.dat", "disk")
            import_tsar(cur, "pref_tsar.dat", "pref")
            verify(cur)
        conn.commit()
        log(f"全部完成! 耗时 {time.time()-t0:.1f}s")
    except Exception as e:
        conn.rollback()
        log(f"ERROR: {e}")
        raise
    finally:
        conn.close()

if __name__ == "__main__":
    main()
