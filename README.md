# 学生选课管理系统（MySQL 版）

一个基于控制台的学生选课管理系统，采用「教务处 / 教师 / 学生」三角色登录，覆盖课程审批、选课退课、成绩录入与统计等完整流程。

原版本基于 SQL Server + `pymssql`，现已完整迁移到 MySQL + `pymysql`。

---

## 一、功能概览

| 角色 | 功能 |
|---|---|
| 教务处（管理员） | 课程设置审批、成绩单打印、统计选课人数、统计课程成绩、添加学生、删除学生 |
| 教师 | 申请增加 / 删除 / 修改课程、录入期末成绩、打印学生名单、修改密码 |
| 学生 | 选课、查看已选课程、成绩查询、退课、修改密码 |

课程的新增、修改、删除不直接改库，而是由教师写入待审批队列（`SQLlist.txt`），教务处审批通过后才真正执行——模拟真实的教务流程。

---

## 二、技术栈

- Python 3.11（本项目在 conda 环境 `aics` 下开发）
- `pymysql` —— MySQL 驱动
- `prettytable` —— 控制台表格输出
- MySQL 8.0 及以上（本项目实测 MySQL Community Server 26.10）

---

## 三、环境准备

```bash
import os
pip install pymysql prettytable
```

确认 MySQL 服务已启动：`Win + R` → 输入 `services.msc` → 找到 `MySQL2610`（或你的服务名）→ 状态应为「正在运行」。

---

## 四、数据库配置

所有连接参数都在 `config.py` 里：

```python
DB_HOST = "127.0.0.1"
DB_USER = "root"
DB_PASS = os.getenv("MYSQL_PWD") or "你的MySQL密码"
DB_NAME = "Student"
DB_CHARSET = "utf8mb4"
```

密码优先读环境变量 `MYSQL_PWD`，读不到才用文件里的兜底值。推荐做法：

```powershell
setx MYSQL_PWD "你的MySQL密码"
```

设置后重启 PyCharm（或重新打开终端）才会生效，生效后可以把 `config.py` 里的兜底密码删掉。

> `config.py` 已加入 `.gitignore`，不会被提交；对外分享项目请用 `config.example.py`（不含密码的模板）。

### 初始化数据库

```bash
python 建库.py            # 库已存在时会先问你是否重建，输 N 即取消
python 建库.py --reset    # 不问，直接清空重建（恢复初始数据）
```

脚本会创建 `Student` 库、四张表，并导入初始数据（users 14 行、student / course / score 各 6 行）。

---

## 五、运行

**方式一：PyCharm**

1. 打开项目目录，确认解释器为 `aics`（Python 3.11.18）；
2. 右键 `main.py` → Run 'main'。

**方式二：命令行**

```powershell
cd /d D:\Python\学生选课管理系统
C:\Users\hp\anaconda3\envs\aics\python.exe main.py
```

或先激活环境：

```powershell
conda activate aics
cd /d D:\Python\学生选课管理系统
python main.py
```

不要直接双击 `main.py`，窗口会一闪而过，看不到报错信息。

**退出程序**：菜单输入 `0` 返回登录页，再输入 `Y` 退出；也可以直接 `Ctrl + C`。

---

## 六、测试账号

| 角色 | 用户名 | 密码 | 说明 |
|---|---|---|---|
| 教务处 | `111111` | `111111` | 账号类型 1 |
| 教师 | `100001` ~ `100007` | 与用户名相同 | 账号类型 2 |
| 学生 | `2023001` | `20230010` | 注意密码比学号多一个 0 |
| 学生 | `2023002` ~ `2023006` | 与用户名相同 | 账号类型 3 |

---

## 七、推荐演示流程

一条动线可以串起所有功能：

1. 教务处登录（`111111`）→ 按 `5` 添加学生（学号用纯数字，如 `2099001`；年龄填数字；性别填「男」或「女」）→ `0` 退出。
2. 教师登录（`100001`）→ 按 `1` 申请增加课程（课程号必须是 6 位数字，如 `000008`）→ `0` 退出。
3. 教务处登录 → 按 `1` 审批 → 输入申请编号 → `Y` 通过。
4. 新学生登录（`2099001` / `12345`）→ 按 `1` 选课 → 输入课程序号 → `0` 退出。
5. 教师登录 → 按 `4` 录入成绩（课程号 `000008`，学号 `2099001`，成绩 0~100）。
6. 该学生登录 → 按 `3` 成绩查询。

注意两点：

- 课程号是 **6 位字符串**，`000001` 不能写成 `1`；
- 成绩 `0` 表示「已选课但未录入」，不是零分。

---

## 八、项目结构

```
学生选课管理系统/
├── main.py                  # 主程序：登录、三个角色菜单、输入校验
├── mysql.py                 # 数据库访问层（连接 + 增删改查封装）
├── config.py                # 数据库连接配置（含密码，已被 git 忽略）
├── config.example.py        # 配置模板（无密码，用于分享）
├── init_mysql.sql           # 建库建表 + 初始数据
├── 建库.py                   # 一键执行 init_mysql.sql（带确认保护）
├── SQLlist.txt              # 运行时生成的待审批 SQL 队列
├── backup_sqlserver/        # 迁移前的 SQL Server 版代码备份
└── .gitignore
```

## 九、数据库结构

```sql
users   (un PK, pd, id)                                  -- 账号：1 教务处 / 2 教师 / 3 学生
student (SN, SNO PK, age, sex)                            -- 学生
course  (CN, CNO PK, TN, TNO, credit, introduction)       -- 课程
score   (SNO, CNO, score)  PRIMARY KEY(SNO, CNO)          -- 选课与成绩，score 为 NULL 表示未录入
```

`score` 表设置了 `(SNO, CNO)` 联合主键与外键级联，因此同一门课不能重复选，删除课程会连带删除其选课记录。

---

## 十、常见问题

| 现象 | 原因与解决办法 |
|---|---|
| `Connection failed!` 后跟 1045 | MySQL 未启动，或 `config.py` 中的账号密码不对 |
| `ModuleNotFoundError: No module named 'pymysql'` | PyCharm 解释器选错，应选 `aics`；或在该环境执行 `pip install pymysql` |
| 登录提示「用户名不存在」/「密码错误」 | 对照第六节账号表，注意 `2023001` 的密码是 `20230010` |
| 「这门课你已经选过了」 | 主键拦截重复选课，属正常提示 |
| 菜单输入字母报错 | 已做输入校验，正常只会提示重新输入；若仍报错说明代码被改回旧版 |
| 中文乱码 | 控制台编码问题，用 PyCharm 运行或在终端执行 `chcp 65001` |

---

## 十一、从 SQL Server 迁移的主要改动

| 项目 | 原（SQL Server） | 现（MySQL） |
|---|---|---|
| 驱动 | `pymssql` | `pymysql` |
| 字符集 | `cp936` | `utf8mb4` |
| 连接参数 | 写死在 `main.py` | 统一放在 `config.py` |
| SQL 写法 | `"... where SNO='%s'" % 学号` 字符串拼接 | `execute(sql, (学号,))` 参数化查询 |
| 表约束 | 无主键外键 | 补主键、唯一约束、级联外键 |
| 空成绩 | 插入空格字符 | 插入 `NULL` |

---

## 十二、已知限制

- 账号密码在 `users.pd` 中以明文存储，仅用于课程演示；生产环境应改为哈希存储。
- 控制台单进程程序，未处理多客户端并发选课超卖问题。
- 审批队列用 `SQLlist.txt` 纯文本存储，适合演示，不适合多人同时操作。
