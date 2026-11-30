# -*- coding: utf-8 -*-
"""
建库脚本：在 MySQL 里创建 Student 库、四张表，并导入初始数据。

用法：
    python 建库.py            # 库已存在时会先问你要不要重建
    python 建库.py --reset    # 不问，直接清空重建（自动化/演示前期用）
"""
import getpass
import os
import sys

import pymysql

import config

HERE = os.path.dirname(os.path.abspath(__file__))
SQL_FILE = os.path.join(HERE, "init_mysql.sql")
DB_NAME = config.DB_NAME


def connect(password):
    return pymysql.connect(host=config.DB_HOST, user=config.DB_USER,
                           password=password, charset=config.DB_CHARSET,
                           autocommit=True)


def main():
    reset = "--reset" in sys.argv

    if not os.path.exists(SQL_FILE):
        sys.exit("找不到 init_mysql.sql，请确认它和本文件在同一目录")

    password = config.DB_PASS or getpass.getpass("请输入 MySQL root 密码：")
    try:
        conn = connect(password)
    except Exception as e:
        sys.exit("连接失败：%s\n请检查 MySQL 服务是否启动、config.py 里的账号密码是否正确" % e)

    cursor = conn.cursor()
    cursor.execute("select schema_name from information_schema.schemata where schema_name=%s", (DB_NAME,))
    if cursor.fetchone() is not None:
        cursor.execute("select count(*) from information_schema.tables "
                       "where table_schema=%s and table_name='users'", (DB_NAME,))
        rows = 0
        if cursor.fetchone()[0]:
            cursor.execute("select count(*) from `%s`.users" % DB_NAME)
            rows = cursor.fetchone()[0]
        print("检测到已存在的 %s 库（users 表 %d 行）。" % (DB_NAME, rows))
        if not reset:
            answer = input("重建会清空现有数据、还原成初始记录，确认重建？(Y/N)：").strip().upper()
            if answer != "Y":
                print("已取消，未做任何修改。")
                conn.close()
                return
    conn.close()

    with open(SQL_FILE, encoding="utf-8") as f:
        content = f.read()

    # 去掉注释行后按分号切分（本脚本里没有存储过程，简单切分即可）
    lines = [ln for ln in content.splitlines() if not ln.strip().startswith("--")]
    statements = [s.strip() for s in "\n".join(lines).split(";") if s.strip()]

    conn = connect(password)
    cursor = conn.cursor()
    for stmt in statements:
        try:
            cursor.execute(stmt)
        except Exception as e:
            print("执行失败:\n%s\n%r" % (stmt[:120], e))
            sys.exit(1)

    conn.select_db(DB_NAME)
    for tab in ("users", "student", "course", "score"):
        cursor.execute("select count(*) from %s" % tab)
        print("%-8s %s 行" % (tab, cursor.fetchone()[0]))

    cursor.execute("select pd from users where un='111111'")
    print("管理员 111111 的密码：", cursor.fetchone()[0])
    cursor.close()
    conn.close()
    print("\n建库完成。运行 python main.py 即可登录。")


if __name__ == "__main__":
    main()
