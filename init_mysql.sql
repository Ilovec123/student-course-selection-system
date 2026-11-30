-- ============================================================
-- 学生选课管理系统：MySQL 建库建表 + 原 SQL Server 数据迁移脚本
-- 用法：mysql -u root -p < init_mysql.sql
--       或在 MySQL Workbench / Navicat 里整段执行
-- ============================================================

DROP DATABASE IF EXISTS Student;
CREATE DATABASE Student DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
USE Student;

-- 用户表：1=教务处 2=教师 3=学生
CREATE TABLE users (
    un VARCHAR(10) NOT NULL PRIMARY KEY COMMENT '用户名/学号/教师号',
    pd VARCHAR(50) DEFAULT NULL COMMENT '密码（明文，仅课程作业用）',
    id CHAR(1) DEFAULT NULL COMMENT '账号类型'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 学生表
CREATE TABLE student (
    SN  VARCHAR(50) DEFAULT NULL COMMENT '姓名',
    SNO VARCHAR(10) NOT NULL PRIMARY KEY COMMENT '学号',
    age VARCHAR(2)  DEFAULT NULL COMMENT '年龄',
    sex VARCHAR(50) DEFAULT NULL COMMENT '性别'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 课程表（列顺序必须保持 CN,CNO,TN,TNO,credit,introduction，
-- 因为代码里有 insert into course values(...) 的按位插入）
CREATE TABLE course (
    CN           VARCHAR(50) DEFAULT NULL COMMENT '课程名',
    CNO          VARCHAR(10) NOT NULL PRIMARY KEY COMMENT '课程号',
    TN           VARCHAR(50) DEFAULT NULL COMMENT '教师名',
    TNO          VARCHAR(10) DEFAULT NULL COMMENT '教师号',
    credit       VARCHAR(10) DEFAULT NULL COMMENT '学分',
    introduction VARCHAR(50) DEFAULT NULL COMMENT '课程简介'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 成绩/选课表：一人一门课只能有一条记录，score 为 NULL 表示已选未录入
CREATE TABLE score (
    SNO   VARCHAR(10) NOT NULL,
    CNO   VARCHAR(10) NOT NULL,
    score INT DEFAULT NULL,
    PRIMARY KEY (SNO, CNO),
    CONSTRAINT fk_score_student FOREIGN KEY (SNO) REFERENCES student(SNO) ON DELETE CASCADE,
    CONSTRAINT fk_score_course  FOREIGN KEY (CNO) REFERENCES course(CNO)  ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

SET NAMES utf8mb4;

-- ---------- users（原 SQL Server 数据） ----------
INSERT INTO users (un, pd, id) VALUES
('100001', '100001', '2'),
('100002', '100002', '2'),
('100003', '100003', '2'),
('100004', '100004', '2'),
('100005', '100005', '2'),
('100006', '100006', '2'),
('100007', '100007', '2'),
('111111', '111111', '1'),
('2023001', '20230010', '3'),
('2023002', '2023002', '3'),
('2023003', '2023003', '3'),
('2023004', '2023004', '3'),
('2023005', '2023005', '3'),
('2023006', '2023006', '3');

-- ---------- student ----------
INSERT INTO student (SN, SNO, age, sex) VALUES
('张三', '2023001', '20', '男'),
('李四', '2023002', '22', '女'),
('王五', '2023003', '19', '男'),
('赵六', '2023004', '21', '女'),
('钱七', '2023005', '20', '男'),
('孙八', '2023006', '19', '女');

-- ---------- course ----------
INSERT INTO course (CN, CNO, TN, TNO, credit, introduction) VALUES
('数据库',       '000001', '钱雪忠', '100001', '2.5', ''),
('大学英语',     '000002', '周迓菁', '100002', '2',   ''),
('游戏程序设计', '000003', '卞则康', '100003', '2.5', ''),
('计算机网络',   '000005', '王晓锋', '100005', '5',   ''),
('羽毛球',       '000006', '王薇',   '100006', '1',   ''),
('最优化',       '000007', '于宏斌', '100007', '3',   '暂无');

-- ---------- score（0 表示已选但未录入，迁移后保留原值） ----------
INSERT INTO score (SNO, CNO, score) VALUES
('2023001', '000001', 90),
('2023001', '000006', 85),
('2023001', '000007', 0),
('2023003', '000001', 0),
('2023004', '000001', 0),
('2023006', '000001', 0);

-- 校验
SELECT 'users' AS tab, COUNT(*) AS rows_now FROM users
UNION ALL SELECT 'student', COUNT(*) FROM student
UNION ALL SELECT 'course',  COUNT(*) FROM course
UNION ALL SELECT 'score',   COUNT(*) FROM score;
