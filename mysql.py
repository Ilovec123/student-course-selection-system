import pymysql
from prettytable import PrettyTable


class mysql():

    def __init__(self, host, user, passwd, database, charset='utf8mb4'):
        """
        Function: 类的初始化函数，数据库对象mysql在初始化时直接连接数据库，并获取cursor对象
        args:
            self:类对象
            host:要连接的数据库ip地址（本机填127.0.0.1，云服务器填公网ip）
            user:连接数据库用户名
            passwd:连接数据库密码
            database:要连接的数据库名
            charset:连接用字符集，MySQL 建议 "utf8mb4"(默认)
        return: None
        """
        try:
            self.database = pymysql.connect(
                host=host,
                user=user,
                password=passwd,
                database=database,
                charset=charset,
                autocommit=False,
            )
            self.cursor = self.database.cursor()
        except Exception as e:
            print("Connection failed!")
            print(e)
            exit(-1)

    @staticmethod
    def is_empty_input(str1, str2):
        """
        func:判断输入字符串是否为空
        """
        if (str1 == "") or (str2 == ""):
            return True
        return False

    def identity(self, username):
        """
        func:判断用户名username的账户类型
        users:用户表  1=教务处 2=教师 3=学生
        """
        self.cursor.execute("select id from users where un=%s", (username,))
        row = self.cursor.fetchone()
        if row is None:
            return None
        return row[0]

    def is_student_exist(self, sno):
        """
        func:通过学号判断学生是否存在
        args:
            sno：需要判断的学号
        return:
            bool
        """
        self.cursor.execute("select 1 from student where SNO=%s", (sno,))
        return self.cursor.fetchone() is not None

    def get_student_course(self, studentid):
        """
        func:获取某位同学已经选择的课程
        """
        self.cursor.execute(
            "select c.CN, c.CNO, c.TN, c.credit "
            "from score s join course c on c.CNO = s.CNO "
            "where s.SNO=%s order by c.CNO",
            (studentid,),
        )
        rows = self.cursor.fetchall()
        if not rows:
            print("暂无选课记录")
            return
        table = PrettyTable(['序号', '课程名', '课程号', '教师名', '学分'])
        for index, row in enumerate(rows, start=1):
            table.add_row([index, row[0], row[1], row[2], row[3]])
        print(table)

    def add_student(self, sn, sno, age, sex):
        """
        func:向数据库添加学生（同时建一个默认密码12345的学生账号）
        """
        self.cursor.execute(
            "insert into student (SN, SNO, age, sex) values (%s, %s, %s, %s)",
            (sn, sno, age, sex),
        )
        self.cursor.execute(
            "insert into users (un, pd, id) values (%s, %s, %s)",
            (sno, '12345', '3'),
        )
        self.database.commit()

    def delete_student(self, sno):
        """
        func:删除学生及其选课记录、账号
        """
        self.cursor.execute("delete from score where SNO=%s", (sno,))
        self.cursor.execute("delete from student where SNO=%s", (sno,))
        self.cursor.execute("delete from users where un=%s", (sno,))
        self.database.commit()

    def modify_pd(self, un, pd):
        """
        func:修改密码
        """
        self.cursor.execute("select pd from users where un=%s", (un,))
        row = self.cursor.fetchone()
        if row is not None and pd == row[0]:
            print("新旧密码相同，请重新输入")
        else:
            self.cursor.execute("update users set pd=%s where un=%s", (pd, un))
            self.database.commit()
            print("密码修改成功")

    def course_exist_by_name(self, coursename):
        """
        func:判断名为coursename的课程是否存在
        args:
            coursename：课程名
        return:
            bool
        """
        self.cursor.execute("select 1 from course where CN=%s", (coursename,))
        return self.cursor.fetchone() is not None

    def course_exist(self, cno):
        """
        func:判断课程号cno的课程是否存在
        args:
            cno：课程号
        return:
            bool
        """
        self.cursor.execute("select 1 from course where CNO=%s", (cno,))
        return self.cursor.fetchone() is not None

    def add_course(self, coursename):
        """
        func:添加课程，课程号按现有最大号+1自动生成（6位，如 000008）
        args:
            coursename：要添加的课程名
        return:
            None
        """
        self.cursor.execute("select CNO from course order by CNO desc limit 1")
        row = self.cursor.fetchone()
        next_no = int(row[0]) + 1 if row and str(row[0]).isdigit() else 1
        self.cursor.execute(
            "insert into course (CNO, CN) values (%s, %s)",
            ("%06d" % next_no, coursename),
        )
        self.database.commit()

    def close(self):
        try:
            self.cursor.close()
            self.database.close()
        except Exception:
            pass
