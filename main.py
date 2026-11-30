import os
import atexit

import pymysql

import mysql as sql
from prettytable import PrettyTable
import config

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
QUEUE_FILE = os.path.join(BASE_DIR, 'SQLlist.txt')


def load_queue():
    """读取待审批 SQL 队列；文件不存在或为空返回空列表，避免 FileNotFoundError"""
    if not os.path.exists(QUEUE_FILE):
        return []
    with open(QUEUE_FILE, 'r', encoding='utf-8') as f:
        text = f.read().strip()
    return eval(text) if text else []


def save_queue(items):
    with open(QUEUE_FILE, 'w', encoding='utf-8') as f:
        f.write(str(items))


def ask_text(prompt):
    """读一行文本，去掉首尾空格（避免多敲空格导致查不到数据）"""
    return input(prompt).strip()


def ask_int(prompt, low, high):
    """读取 low~high 之间的整数；输入空、字母、越界都重新提示，不会崩"""
    while True:
        raw = input(prompt).strip()
        if raw.isdigit():
            value = int(raw)
            if low <= value <= high:
                return value
        print("输入无效，请输入 %d~%d 之间的数字" % (low, high))


def ask_yes_no(prompt):
    """只接受 Y / N"""
    while True:
        raw = input(prompt).strip().upper()
        if raw == 'Y':
            return True
        if raw == 'N':
            return False
        print("请输入 Y 或 N")


def esc(value):
    """把单引号转义，拼进待审批 SQL 时不会破坏语句"""
    return str(value).replace("'", "''")


# 数据库连接参数统一放在 config.py 里，改那一处就行
db = sql.mysql(config.DB_HOST, config.DB_USER, config.DB_PASS, config.DB_NAME, config.DB_CHARSET)
atexit.register(db.close)


while True:
    print("----------------------")
    print("       用户登录")
    input_username = ask_text("请输入用户名：")
    input_password = ask_text("请输入密码：")
    print("----------------------")
    if db.is_empty_input(input_username, input_password):
        print("用户名或密码不能为空")
        continue
    db.cursor.execute("select pd from users where un=%s", (input_username,))
    row = db.cursor.fetchone()
    if row is None:
        print("用户名不存在")
        continue
    if str(row[0]) != input_password:
        print("密码错误")
        continue
    print("登陆成功！")
    if db.identity(input_username) == '1':
        # 显示教务处菜单，读入操作代码
        print("""                  **********************************
                  * 操作列表：                       *
                  *  1、课程设置审批     2、成绩单打印  * 
                  *  3、统计选课人数     4、统计成绩    *
                  *  5、添加学生        6、删除学生    * 
                  *  0、退出程序                     *
                  **********************************""")
        while True:
            op = ask_int("请输入要进行的操作序号：", 0, 6)
            # 1、课程设置审批
            if op == 1:
                while True:
                    l = load_queue()
                    if len(l) == 0:
                        print("没有申请需要审批")
                        break
                    for idx, item in enumerate(l, start=1):
                        print(idx, item)
                    k = ask_int("请输入需要审批的序号（0 返回）：", 0, len(l))
                    if k == 0:
                        break
                    if not ask_yes_no("请选择是否通过（Y/N）："):
                        l.pop(k-1)
                        save_queue(l)
                        print("已驳回该申请")
                        continue
                    try:
                        db.cursor.execute(l[k-1])
                        db.database.commit()
                        l.pop(k-1)
                        save_queue(l)
                        print("审批通过，已执行该 SQL")
                    except Exception as e:
                        db.database.rollback()
                        print("执行失败：%s" % e)
                        print("该申请保留在队列中，请检查后重试")
                        break
            # 2、成绩单生成
            elif op == 2:
                db.cursor.execute(
                    "select st.SN, s.CNO, c.CN, s.score from score s "
                    "left join student st on st.SNO = s.SNO "
                    "left join course c on c.CNO = s.CNO"
                )
                a = db.cursor.fetchall()
                if not a:
                    print("目前没有任何选课/成绩记录")
                    continue
                table = PrettyTable(['姓名', '课程号', '课程名', '成绩'])
                for i in a:
                    table.add_row([i[0], i[1], i[2], i[3]])
                print(table)
            # 3、统计选课人数
            elif op == 3:
                cno = ask_text("请输入课程号：")
                if not db.course_exist(cno):
                    print("课程不存在")
                    continue
                db.cursor.execute("select COUNT(SNO) from score where CNO=%s", (cno,))
                num = db.cursor.fetchone()
                print("该课程选课人数为：", num[0])
            # 4、成绩统计
            elif op == 4:
                cno = ask_text("请输入课程号：")
                if not db.course_exist(cno):
                    print("课程不存在")
                    continue
                db.cursor.execute("select MAX(score),MIN(score),AVG(score) FROM score where CNO=%s", (cno,))
                n = db.cursor.fetchone()
                if n[0] is None:
                    print("该课程还没有录入任何成绩")
                    continue
                print("该课程最高成绩为：", n[0])
                print("该课程最低成绩为：", n[1])
                print("该课程平均成绩为：%.2f" % float(n[2]))
                db.cursor.execute("select COUNT(*) from score where CNO=%s and score>=60", (cno,))
                m = db.cursor.fetchone()
                print("该课程及格人数为：", m[0])
            elif op == 5:
                sn = ask_text("请输入学生姓名：")
                if not sn:
                    print("姓名不能为空")
                    continue
                sno = ask_text("请输入学生学号：")
                if not sno.isdigit():
                    print("学号必须是纯数字")
                    continue
                age = ask_int("请输入学生年龄：", 1, 120)
                sex = ask_text("请输入学生性别（男/女）：")
                if sex not in ('男', '女'):
                    print("性别只能填 男 或 女")
                    continue
                try:
                    db.add_student(sn, sno, str(age), sex)
                    print("添加学生成功！")
                except pymysql.err.IntegrityError:
                    db.database.rollback()
                    print("添加失败：该学号已存在")
            elif op == 6:
                sno = ask_text("请输入需要删除的学生学号：")
                if not db.is_student_exist(sno):
                    print("该学号不存在")
                    continue
                if not ask_yes_no("删除会同时清掉其选课记录和账号，确认删除？（Y/N）："):
                    print("已取消")
                    continue
                db.delete_student(sno)
                print("删除学生成功！")
            elif op == 0:
                break
    elif db.identity(input_username) == '2':
        # 显示教师菜单，读入操作代码
        print("""              ****************************************
              *  操作列表：                            *
              * 1、申请增加课程信息    2、申请删除课程信息  *    
              *  3、申请修改课程信息    4、录入期末成绩    *
              *  5、打印学生名单       6、修改密码        *
              *  0、退出程序                           *
              ****************************************""")
        while True:
            op = ask_int("请输入要进行的操作序号：", 0, 6)
            # 1、申请增加课程信息
            if op == 1:
                cn = ask_text("请输入课程名称：")
                if not cn:
                    print("课程名称不能为空")
                    continue
                cno = ask_text("请输入课程号（6 位数字，如 000008）：")
                if not (cno.isdigit() and len(cno) == 6):
                    print("课程号必须是 6 位数字")
                    continue
                if db.course_exist(cno):
                    print("该课程号已存在")
                    continue
                tn = ask_text("请输入教师名字：")
                tno = ask_text("请输入教师号：")
                if not tno.isdigit():
                    print("教师号必须是纯数字")
                    continue
                credit = ask_text("请输入学分（如 2 或 2.5）：")
                try:
                    float(credit)
                except ValueError:
                    print("学分必须是数字")
                    continue
                introduction = ask_text("请输入课程简介（可留空）：")
                l = load_queue()
                l.append("insert into course (CN, CNO, TN, TNO, credit, introduction) "
                         "values ('%s','%s','%s','%s','%s','%s')"
                         % (esc(cn), esc(cno), esc(tn), esc(tno), esc(credit), esc(introduction)))
                save_queue(l)
                print("申请成功！请等待教务处审批")
            # 2、申请删除课程信息
            elif op == 2:
                cno = ask_text("请输入所要删除的课程的课程号：")
                if not db.course_exist(cno):
                    print("课程不存在")
                    continue
                l = load_queue()
                l.append("delete from course where CNO='%s'" % esc(cno))
                save_queue(l)
                print("申请成功！注意：审批通过后会连同该课程的选课记录一起删除")
            # 3、申请修改课程信息
            elif op == 3:
                cno = ask_text("请输入您要修改课程的课程号：")
                db.cursor.execute("select * from course where CNO=%s", (cno,))
                inf = db.cursor.fetchone()
                if inf is None:
                    print("课程不存在")
                    continue
                column = ['CN', 'CNO', 'TN', 'TNO', 'credit', 'introduction']
                print("""                    ***************************
                    *  修改列表：               *
                    *  1、课程名称    2、课程号   *
                    *  3、教师姓名    4、教师号   *
                    *  5、学分       6、课程简介  *
                    *  0、退出修改               *    
                    ****************************""")
                while True:
                    op = ask_int("请输入您要修改的属性（0 返回）：", 0, 6)
                    if op == 0:
                        break
                    new_inf = ask_text("请输入修改后的信息：")
                    if not new_inf:
                        print("修改内容不能为空")
                        continue
                    l = load_queue()
                    # 注意 where 用的是原课程号 inf[1]，不是被修改的那个字段值
                    l.append("update course set %s='%s' where CNO='%s'"
                             % (column[op-1], esc(new_inf), esc(inf[1])))
                    save_queue(l)
                    print("申请成功！请等待教务处审批")
            # 4、录入期末成绩
            elif op == 4:
                cno = ask_text("请输入课程号：")
                if not db.course_exist(cno):
                    print("课程不存在")
                    continue
                db.cursor.execute("select * from score where CNO=%s", (cno,))
                score_list = db.cursor.fetchall()
                if not score_list:
                    print("该课程还没有学生选课")
                    continue
                table = PrettyTable(['学号', '课程号', '成绩'])
                for i in score_list:
                    table.add_row(list(i))
                print(table)
                sno = ask_text("请输入学生学号：")
                db.cursor.execute("select 1 from score where SNO=%s and CNO=%s", (sno, cno))
                if db.cursor.fetchone() is None:
                    print("该学生没有选这门课，无法录入")
                    continue
                score = ask_int("请输入成绩（0~100）：", 0, 100)
                db.cursor.execute("update score set score=%s where SNO=%s and CNO=%s", (score, sno, cno))
                db.database.commit()
                print("录入成功！")
            # 5、打印学生名单
            elif op == 5:
                cno = ask_text('请输入课程号：')
                if not db.course_exist(cno):
                    print("课程不存在")
                    continue
                db.cursor.execute("select SNO from score where CNO=%s", (cno,))
                a = db.cursor.fetchall()
                if not a:
                    print("该课程还没有学生选")
                    continue
                table = PrettyTable(['学号', '姓名'])
                for i in a:
                    db.cursor.execute("select SN from student where SNO=%s", (i[0],))
                    b = db.cursor.fetchone()
                    table.add_row([i[0], b[0] if b else '未知'])
                print(table)
            # 6、修改密码
            elif op == 6:
                new_pd = ask_text("请输入新密码：")
                if not new_pd:
                    print("密码不能为空")
                    continue
                if new_pd != ask_text("请再次输入新密码："):
                    print("两次输入不一致，请重试")
                    continue
                db.modify_pd(input_username, new_pd)
            elif op == 0:
                break
    elif db.identity(input_username) == '3':
        # 显示学生菜单，读入操作代码
        print("""               *******************************
               *  操作列表：                   *
               *  1、选课       2、查看已选课程  *     
               *  3、成绩查询    4、退课        *
               *  5、修改密码    0、退出登陆     *  
               *******************************""")
        while True:
            op = ask_int("请输入要进行的操作序号：", 0, 5)
            # 1、选课
            if op == 1:
                db.cursor.execute("select * from course")
                course_list = db.cursor.fetchall()
                if not course_list:
                    print("目前没有可选课程")
                    continue
                table = PrettyTable(['序号', '课程名', '课程号', '教师名', '教师号', '学分', '课程简介'])
                for i, c in enumerate(course_list, start=1):
                    table.add_row([i, c[0], c[1], c[2], c[3], c[4], c[5]])
                print(table)
                index = ask_int('请输入你所选课程的序号（0 返回）：', 0, len(course_list))
                if index == 0:
                    continue
                try:
                    db.cursor.execute(
                        "insert into score (SNO, CNO, score) values (%s, %s, NULL)",
                        (input_username, course_list[index-1][1]),
                    )
                    db.database.commit()
                    print('恭喜您，选课成功！')
                except pymysql.err.IntegrityError:
                    db.database.rollback()
                    print('这门课你已经选过了，不能重复选')
            # 2、查看已选课程
            elif op == 2:
                print("你已经选择了如下课程")
                db.get_student_course(input_username)
            # 3、成绩查询
            elif op == 3:
                db.cursor.execute("select * from score where SNO=%s", (input_username,))
                score_list = db.cursor.fetchall()
                if not score_list:
                    print("你还没有选课")
                    continue
                db.cursor.execute("select SN from student where SNO=%s", (input_username,))
                sn = db.cursor.fetchone()
                table = PrettyTable(['姓名', '课程名', '课程号', '教师名', '学分', '成绩'])
                for i in score_list:
                    db.cursor.execute("select * from course where CNO=%s", (i[1],))
                    c = db.cursor.fetchone()
                    table.add_row([sn[0] if sn else '未知', c[0] if c else '未知',
                                   i[1], c[2] if c else '未知', c[4] if c else '未知', i[2]])
                print(table)
                db.cursor.execute("select MAX(score),MIN(score),AVG(score) from score where SNO=%s", (input_username,))
                s = db.cursor.fetchone()
                if s is None or s[0] is None:
                    print("暂无已录入的成绩")
                else:
                    print("最高成绩为%d" % s[0])
                    print("最低成绩为%d" % s[1])
                    print("平均成绩为%.1f" % float(s[2]))
            # 4、退课
            elif op == 4:
                db.cursor.execute("select count(*) from score where SNO=%s", (input_username,))
                if db.cursor.fetchone()[0] == 0:
                    print("你还没有选课，无需退课")
                    continue
                db.get_student_course(input_username)
                cno = ask_text("请输入您要退掉课程的课程号：")
                db.cursor.execute("delete from score where SNO=%s and CNO=%s", (input_username, cno))
                if db.cursor.rowcount == 0:
                    db.database.rollback()
                    print("退课失败：你没有选这门课")
                else:
                    db.database.commit()
                    print("退课成功！")
            # 5、修改密码
            elif op == 5:
                new_pd = ask_text("请输入新密码：")
                if not new_pd:
                    print("密码不能为空")
                    continue
                if new_pd != ask_text("请再次输入新密码："):
                    print("两次输入不一致，请重试")
                    continue
                db.modify_pd(input_username, new_pd)
            elif op == 0:
                break
    if not ask_yes_no("是否退出系统(Y/N)："):
        continue
    break
print("您已成功退出系统")
