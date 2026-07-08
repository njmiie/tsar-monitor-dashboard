-- ============================================================
-- 服务器监控数据可视化 —— MySQL 建库脚本
-- 数据库: tsar_monitor
-- 表: host_detail / mod_detail / tsar_detail
-- ============================================================

DROP DATABASE IF EXISTS tsar_monitor;
CREATE DATABASE tsar_monitor DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
USE tsar_monitor;

-- ---------- 1. 主机信息明细表 ----------
CREATE TABLE host_detail (
    hostid      VARCHAR(20)  NOT NULL COMMENT '主机ID(主键)',
    hostname    VARCHAR(100)          COMMENT '主机FQDN名',
    owner       VARCHAR(50)           COMMENT '负责人',
    model       VARCHAR(50)           COMMENT '硬件型号',
    location1   VARCHAR(50)           COMMENT '机房位置',
    location2   VARCHAR(50)           COMMENT '机柜编号',
    PRIMARY KEY (hostid)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='主机信息明细表';

-- ---------- 2. 指标(MOD)字典表 ----------
CREATE TABLE mod_detail (
    `mod`     VARCHAR(50)  NOT NULL COMMENT '指标代码(主键)',
    type    VARCHAR(10)           COMMENT '资源类型 disk/pref',
    `desc`  VARCHAR(100)          COMMENT '指标中文说明',
    unit    VARCHAR(20)           COMMENT '单位',
    tag     VARCHAR(50)           COMMENT '指标分类标签',
    PRIMARY KEY (`mod`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='指标字典表';

-- ---------- 3. 采集明细表(事实表) ----------
CREATE TABLE tsar_detail (
    id      BIGINT       NOT NULL AUTO_INCREMENT COMMENT '自增主键',
    ts      BIGINT       NOT NULL                COMMENT '采集时间戳(毫秒)',
    hostid  VARCHAR(20)  NOT NULL                COMMENT '主机ID(外键)',
    type    VARCHAR(10)  NOT NULL                COMMENT '资源类型 disk/pref',
    `mod`     VARCHAR(50)  NOT NULL                COMMENT '指标代码(外键)',
    value   DECIMAL(20,4)                         COMMENT '采集值',
    tag     VARCHAR(50)                           COMMENT '指标分类标签',
    dt      DATETIME                              COMMENT '解析后的时间(年月日时分)',
    PRIMARY KEY (id),
    INDEX idx_hostid (hostid),
    INDEX idx_mod    (`mod`),
    INDEX idx_ts     (ts),
    INDEX idx_dt     (dt),
    INDEX idx_type   (type),
    CONSTRAINT fk_tsar_host FOREIGN KEY (hostid) REFERENCES host_detail(hostid),
    CONSTRAINT fk_tsar_mod  FOREIGN KEY (`mod`)   REFERENCES mod_detail(`mod`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='采集明细表(disk_tsar+pref_tsar)';
